#include "archive.hpp"
#include <fstream>
#include <iostream>
using namespace pm;
int main(int argc, char **argv) try {
    std::string ref;
    bool control = argc >= 3 && std::string_view(argv[argc - 2]) == "--control";
    if ((argc == 5 || argc == 8) &&
        (control || std::string_view(argv[argc - 2]) == "--references") && *argv[argc - 1]) {
        ref = argv[argc - 1];
        argc -= 2;
    }
    if (argc != 3 && argc != 6)
        throw std::invalid_argument("simulate CAPTURE NEW_DIR [LATENCY_MS EDGE_CENTS SKEW_CENTS] "
                                    "[--references FILE | --control FILE]");
    Controls c;
    if (argc == 6) {
        auto ms = std::stoi(argv[3]);
        if (ms < 0 || ms > 60000)
            throw std::invalid_argument("invalid latency");
        c.latency = ms * 1000LL;
        c.min_edge = std::stod(argv[4]) / 100;
        c.skew = std::stod(argv[5]) / 100;
    }
    fs::path root = argv[1], out = argv[2];
    if (!fs::create_directory(out))
        throw std::runtime_error("new output directory required");
    std::ofstream fills(out / "fills.tsv");
    fills.exceptions(std::ios::failbit | std::ios::badbit);
    ReferenceTape refs(ref);
    // Both replays use the same point-in-time coverage. The control changes only the
    // valuation input, so eligibility cannot account for a performance difference.
    auto pricing = [control](Signal signal) {
        if (control)
            signal.reference.reset();
        return microprice(signal);
    };
    Pilot pilot(c, fills, pricing, refs.provider());
    std::ifstream specs(root / "markets.jsonl");
    std::vector<std::pair<size_t, std::string>> tracked;
    size_t index = 0;
    for (std::string line; std::getline(specs, line);) {
        auto spec = parse_spec(Json::parse(line));
        if (refs.observations().contains(spec.id))
            tracked.emplace_back(index, spec.id);
        pilot.add(std::move(spec));
        ++index;
    }
    std::ofstream samples;
    if (!ref.empty()) {
        samples.exceptions(std::ios::failbit | std::ios::badbit);
        samples.open(out / "midpoints.tsv");
        samples << "us\tid\tgeneration\tmid\tfair\tsource\n" << std::setprecision(12);
    }
    Time next = 0;
    auto sample = [&](Time now) {
        if (tracked.empty())
            return;
        constexpr Time minute = 60000000;
        if (!next)
            next = (now / minute + 1) * minute;
        if (now - next > 90000000000LL)
            throw std::runtime_error("invalid time jump");
        while (next <= now) {
            // At each boundary, use only the book in force before the incoming event.
            // Keep future mids even after a forecast expires so the original target is fixed.
            for (auto &[i, id] : tracked) {
                auto book = pilot.midpoint(i, next);
                if (!book)
                    continue;
                samples << next << '\t' << id << '\t' << book->second << '\t' << book->first
                        << '\t';
                if (auto obs = refs.get(id, next))
                    samples << obs->probability << '\t' << obs->source;
                else
                    samples << '\t';
                samples << '\n';
            }
            next += minute;
        }
    };
    auto end = play(root, [&](Time t, size_t i, const Event &e) {
        sample(t);
        pilot.on(t, i, e);
    });
    sample(end);
    pilot.advance(end);
    std::ofstream summary(out / "stats.tsv");
    summary.exceptions(std::ios::failbit | std::ios::badbit);
    pilot.report(end, summary);
    std::cout << "equity=" << pilot.pnl() << " killed=" << pilot.killed() << '\n';
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
