#include "archive.hpp"
#include <fstream>
#include <iostream>
#include <memory>
using namespace pm;
namespace {
constexpr Time second = 1000000, minute = 60 * second;
struct Touch {
    Units b = 0, a = 0, bq = 0, aq = 0;
};
struct State {
    Book book;
    Time updated = 0;
    bool live = false, main = false;
    int episode = 0;
    Units buy = 0, sell = 0;
    Touch touch(Time t) const {
        if (!live || !book.valid() || t - updated > 30 * second)
            return {};
        return {book.bid(), book.ask(), book.bids.rbegin()->second, book.asks.begin()->second};
    }
};
struct Queue {
    Units price = 0, ahead = 0, filled = 0;
    void consume(Units n, bool through) {
        if (!price)
            return;
        // A cancellation never advances the simulated queue. A print through the price
        // clears displayed priority, but we still cap execution by actual printed size.
        if (through)
            ahead = 0;
        auto used = std::min(n, ahead);
        ahead -= used;
        filled += std::min(5 * scale - filled, n - used);
    }
};
struct Row {
    Touch initial, arrive, stress;
    Queue yes, no;
    int generation = 0;
    Units buy = 0, sell = 0;
    bool gap = false;
};
struct Grid {
    gzFile output;
    std::vector<State> states;
    std::vector<Row> rows;
    Time boundary = 0;
    int phase = 0;
    size_t count = 0;
    explicit Grid(gzFile file, const fs::path &root) : output(file) {
        std::ifstream f(root / "markets.jsonl");
        for (std::string s; std::getline(f, s);)
            states.emplace_back().main = Json::parse(s).at("main");
        rows.resize(states.size());
        gzputs(output, "us\tindex\tgeneration\tbid\task\tbq\taq\tbuy\tsell\tbid250\task250\tbq250\t"
                       "aq250\tbid1000\task1000\tbq1000\taq1000\tmaker_yes\tmaker_no\n");
    }
    void emit(size_t i) {
        auto &r = rows[i];
        if (!r.initial.b && !r.arrive.b)
            return;
        std::string line;
        line.reserve(180);
        auto put = [&](int64_t n) {
            line += std::to_string(n);
            line += '\t';
        };
        auto write = [&](Touch q) {
            put(q.b);
            put(q.a);
            put(q.bq);
            put(q.aq);
        };
        put(boundary);
        put(i);
        put(r.generation);
        write(r.initial);
        put(r.buy);
        put(r.sell);
        write(r.arrive);
        write(r.stress);
        put(r.yes.filled);
        put(r.no.filled);
        line.back() = '\n';
        if (gzwrite(output, line.data(), line.size()) != int(line.size()))
            throw std::runtime_error("grid write failed");
        ++count;
    }
    void advance(Time t) {
        if (!boundary)
            boundary = (t / minute + 1) * minute;
        // Read the book just before each scheduled boundary. The row includes future
        // executions for the simulator, never for the signal callback.
        constexpr Time offsets[] = {0, 250000, second, 30 * second};
        while (t >= boundary + offsets[phase]) {
            auto at = boundary + offsets[phase];
            for (size_t i = 0; i < states.size(); ++i) {
                auto &s = states[i];
                if (!s.main)
                    continue;
                auto &r = rows[i];
                if (phase == 0) {
                    r = {};
                    r.initial = s.touch(at);
                    r.generation = s.episode;
                    r.buy = std::exchange(s.buy, 0);
                    r.sell = std::exchange(s.sell, 0);
                } else if (phase == 1 && !r.gap) {
                    auto q = r.arrive = s.touch(at);
                    if (q.b && r.initial.b == q.b)
                        r.yes = {q.b, q.bq};
                    if (q.a && r.initial.a == q.a)
                        r.no = {q.a, q.aq};
                } else if (phase == 2 && !r.gap)
                    r.stress = s.touch(at);
                else if (phase == 3)
                    emit(i);
            }
            if (++phase == 4) {
                phase = 0;
                boundary += minute;
            }
        }
    }
    void update(Time t, size_t i, const Event &e) {
        advance(t);
        auto &s = states.at(i);
        if (!s.main)
            return;
        auto &r = rows[i];
        if (e.kind == 'G' || e.kind == 'Y' || e.kind == 'N') {
            s.book = {};
            s.live = false;
            s.buy = s.sell = 0;
            ++s.episode;
            r.gap = true;
            return;
        }
        if (e.kind == 'T') {
            if (!s.live)
                return;
            auto [p, n] = e.levels.at(0);
            (p > 0 ? s.buy : s.sell) += n;
            if (phase < 2 || r.gap || e.exchange < boundary + 250000 || e.exchange > t + second ||
                t - e.exchange > 2 * second || !s.book.valid() || t - s.updated > 30 * second)
                return;
            if (p < 0 && -p <= r.yes.price)
                r.yes.consume(n, -p < r.yes.price);
            if (p > 0 && p >= r.no.price)
                r.no.consume(n, p > r.no.price);
            return;
        }
        if (e.kind == 'S') {
            s.live = true;
            s.book = {};
        }
        if (!s.live)
            return;
        for (auto [p, n] : e.levels) {
            auto price = std::abs(p);
            if (e.kind == 'D')
                n += (p > 0 ? s.book.bids : s.book.asks)[price];
            if (n < 0)
                throw std::runtime_error("negative depth");
            s.book.set(p > 0, price, n);
        }
        s.updated = t;
    }
};
} // namespace
int main(int argc, char **argv) try {
    if (argc != 3)
        throw std::invalid_argument("grid ROOT NEW.tsv.gz");
    std::unique_ptr<gzFile_s, decltype(&gzclose)> f(gzopen(argv[2], "wbx2"), gzclose);
    if (!f)
        throw std::runtime_error("new grid file required");
    Grid g(f.get(), argv[1]);
    auto end = play(argv[1], [&](Time t, size_t i, const Event &e) { g.update(t, i, e); });
    g.advance(end);
    if (gzclose(f.release()) != Z_OK)
        throw std::runtime_error("incomplete grid");
    std::cout << g.count << " rows through " << end << '\n';
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
