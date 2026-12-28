#include "deadline.hpp"
#include "archive.hpp"
#include "outcomes.hpp"
#include "sign.hpp"
#include "socket.hpp"
#include <atomic>
#include <csignal>
#include <curl/curl.h>
#include <fstream>
#include <iostream>
#include <thread>
using namespace pm;
using namespace std::chrono_literals;
namespace {
volatile std::sig_atomic_t stopping = 0;
void interrupt(int) {
    stopping = 1;
}
struct Capture {
    fs::path path;
    std::ofstream fills, status, specs;
    Archive tape;
    ReferenceTape references;
    Pilot engine;
    std::mutex lock;
    Index positions;
    size_t applied = 0;
    std::atomic_bool failed = false;
    Time epoch = utc();
    Clock::time_point origin = Clock::now();
    size_t count = 0, events = 0, restarts = 0;
    std::array<size_t, 2> seen{}, trades{};
    std::vector<std::jthread> workers;
    Capture(const fs::path &dir, const std::string &ref, Controls controls)
        : path(dir), fills(dir / "fills.tsv"), status(dir / "health.tsv"),
          specs(dir / "markets.jsonl"), tape(dir), references(ref),
          engine(controls, fills, microprice, references.provider()) {
        for (auto f : {&fills, &status, &specs})
            f->exceptions(std::ios::badbit | std::ios::failbit);
        status << "seconds\tmarkets\tk_books\tp_books\tk_trades\tp_trades\tevents\trestarts\tfree_"
                  "mb\treserved\tpnl\tkilled\n";
    }
    Time now() const {
        return epoch +
               std::chrono::duration_cast<std::chrono::microseconds>(Clock::now() - origin).count();
    }
    void publish(bool k, size_t i, const Event &e) {
        // One receipt clock and one critical section serialize portfolio reservations across
        // venues.
        std::lock_guard guard(lock);
        if (failed)
            return;
        auto t = now();
        if (e.kind == 'S' && !engine.stats(i).books)
            ++seen[!k];
        if (e.kind == 'T')
            ++trades[!k];
        try {
            engine.on(t, i, e);
            tape.append(t, i, e);
            ++events;
        } catch (const DepthError &) {
            throw;
        } catch (...) {
            failed = true;
            throw;
        }
    }
    void start(bool k, Index group) {
        auto shard = workers.size();
        workers.emplace_back([this, k, shard, ids = std::move(group)](std::stop_token stop) {
            int backoff = 1;
            while (!stop.stop_requested() && !failed) {
                auto began = Clock::now();
                try {
                    listen(stop, k, ids, [&](size_t i, const Event &e) { publish(k, i, e); });
                } catch (const std::exception &e) {
                    if (failed || stop.stop_requested())
                        break;
                    {
                        std::lock_guard guard(lock);
                        ++restarts;
                        // Never print a raw response, signed header, or JSON exception payload.
                        std::string reason = e.what();
                        if (reason.size() > 64 || reason.starts_with("["))
                            reason = "invalid market frame";
                        std::cerr << (k ? "K" : "P") << " shard " << shard << " resync: " << reason
                                  << '\n';
                    }
                    // A new connection gets all initial snapshots. Invalidate every outstanding
                    // queue on this subscription before any replacement can enter the engine.
                    try {
                        for (auto &[id, i] : ids)
                            publish(k, i, {'G'});
                    } catch (...) {
                        failed = true;
                        break;
                    }
                    if (Clock::now() - began > 180s)
                        backoff = 1;
                    // Stagger reconnects after a shared outage so snapshots do not arrive together.
                    for (int i = 0; i < backoff * 10 + int(shard % 17) && !stop.stop_requested();
                         ++i)
                        std::this_thread::sleep_for(100ms);
                    backoff = std::min(backoff * 2, 60);
                }
            }
        });
    }
    void extend(const fs::path &file) {
        std::ifstream src(file);
        if (!src)
            throw std::runtime_error("manifest missing");
        size_t lines = 0;
        std::array<std::vector<Index>, 2> chunks;
        for (std::string line; std::getline(src, line);) {
            if (lines++ < count)
                continue;
            auto spec = parse_spec(Json::parse(line));
            bool k = spec.id[0] == 'K';
            auto &groups = chunks[!k];
            if (groups.empty() || groups.back().size() >= (k ? 1000 : 500))
                groups.emplace_back();
            groups.back().emplace(spec.id.substr(2), count);
            std::lock_guard guard(lock);
            if (!positions.emplace(spec.id, count).second)
                throw std::runtime_error("duplicate listing");
            engine.add(std::move(spec));
            specs << line << '\n';
            ++count;
        }
        // Spread high-volume markets across connections. Adjacent manifest rows are
        // volume sorted, which can otherwise overwhelm the first socket during a burst.
        for (auto &groups : chunks)
            if (groups.size() > 1) {
                std::vector<Index> balanced(groups.size());
                size_t n = 0;
                for (auto &group : groups)
                    for (auto &[id, index] : group)
                        balanced[n++ % balanced.size()].emplace(id, index);
                groups.swap(balanced);
            }
        specs.flush();
        if (!count || lines < count)
            throw std::runtime_error("missing or shortened manifest");
        for (size_t n = 0; n < std::max(chunks[0].size(), chunks[1].size()); ++n)
            for (int j : {0, 1})
                if (n < chunks[j].size() && !stopping && !failed) {
                    start(!j, std::move(chunks[j][n]));
                    // Pace TLS startup so the first few minutes do not overload the data providers.
                    std::this_thread::sleep_for(100ms);
                }
    }
    void emergency() {
        if (!engine.killed()) {
            // A manual halt must also halt a later replay at the identical receipt time.
            auto t = now();
            engine.on(t, 0, {'X'});
            tape.append(t, 0, {'X'});
        }
    }
    bool health() {
        auto mb = fs::space(path).available / 1048576;
        std::lock_guard guard(lock);
        if (fs::exists(path / "KILL") && !engine.killed())
            emergency();
        // Record the local receipt clock as well as resolution time. A later replay sees
        // the same evidence, including any delay between finalization and public discovery.
        auto verified = path / "verified.tsv";
        if (fs::exists(verified)) {
            auto receipts = outcomes(verified, positions);
            if (receipts.size() < applied)
                throw std::runtime_error("truncated outcomes");
            while (applied < receipts.size()) {
                auto r = receipts.at(applied);
                auto t = now();
                if (r.resolved > t)
                    break;
                Event result{r.kind, {}, r.resolved};
                engine.on(t, r.index, result);
                tape.append(t, r.index, result);
                ++events;
                ++applied;
            }
        }
        tape.flush();
        fills.flush();
        status << (now() - epoch) / 1000000 << '\t' << count << '\t' << seen[0] << '\t' << seen[1]
               << '\t' << trades[0] << '\t' << trades[1] << '\t' << events << '\t' << restarts
               << '\t' << mb << '\t' << engine.reserved() << '\t' << engine.pnl() << '\t'
               << engine.killed() << std::endl;
        // Preserve headroom for the final census and research output before the disk fills.
        return mb > 4096;
    }
    void run(const fs::path &manifest, int duration) {
        auto stamp = fs::last_write_time(manifest);
        extend(manifest);
        auto deadline = origin + std::chrono::seconds(duration);
        auto check = Clock::now();
        while (!stopping && !failed && Clock::now() < deadline) {
            pm::check_deadline();
            if (Clock::now() >= check) {
                {
                    std::lock_guard guard(lock);
                    references.refresh();
                }
                if (!health()) {
                    std::cerr << "disk reserve reached\n";
                    break;
                }
                auto latest = fs::last_write_time(manifest);
                if (latest != stamp) {
                    extend(manifest);
                    stamp = latest;
                }
                check = Clock::now() + 15s;
            }
            if (fs::exists(path / "KILL")) {
                std::lock_guard guard(lock);
                if (!engine.killed())
                    emergency();
            }
            std::this_thread::sleep_for(250ms);
        }
        for (auto &worker : workers)
            worker.request_stop();
        workers.clear();
        if (failed)
            throw std::runtime_error("capture integrity failure");
        health();
        auto end = now();
        engine.advance(end);
        tape.finish(end);
        std::ofstream report(path / "stats.tsv");
        report.exceptions(std::ios::badbit | std::ios::failbit);
        engine.report(end, report);
        report.close();
        std::cout << "seconds=" << (end - epoch) / 1000000 << " events=" << events
                  << " restarts=" << restarts << " K=" << seen[0] << " P=" << seen[1]
                  << " equity=" << engine.pnl() << " killed=" << engine.killed() << '\n';
        if (!seen[0] || !seen[1])
            throw std::runtime_error("incomplete venue coverage");
    }
};
} // namespace
int main(int argc, char **argv) try {
    pm::arm_deadline();
    Controls controls;
    if (argc >= 6 && std::string_view(argv[argc - 2]) == "--policy") {
        controls.policy = policy(argv[argc - 1]);
        argc -= 2;
    }
    if (argc != 4 && !(argc == 6 && std::string_view(argv[4]) == "--references" && *argv[5]))
        throw std::invalid_argument("record MANIFEST NEW_DIR SECONDS [--references FILE]");
    auto n = std::string(argv[3]);
    if (n.empty() || n.find_first_not_of("0123456789") != std::string::npos || std::stoi(n) < 1 ||
        std::stoi(n) > 86400)
        throw std::invalid_argument("duration must be 1..86400 seconds");
    market_headers();
    if (curl_global_init(CURL_GLOBAL_DEFAULT) != CURLE_OK)
        return 1;
    std::signal(SIGTERM, interrupt);
    std::signal(SIGINT, interrupt);
    if (!fs::create_directory(argv[2]))
        throw std::runtime_error("new directory required");
    Capture(argv[2], argc == 6 ? argv[5] : "", controls).run(argv[1], std::stoi(n));
    curl_global_cleanup();
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
