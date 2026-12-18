#include "archive.hpp"
#include <fstream>
#include <iostream>
using namespace pm;
int main(int argc, char **argv) try {
    std::string ref;
    if ((argc == 5 || argc == 8) && std::string_view(argv[argc - 2]) == "--references" &&
        *argv[argc - 1]) {
        ref = argv[argc - 1];
        argc -= 2;
    }
    if (argc != 3 && argc != 6)
        throw std::invalid_argument(
            "simulate CAPTURE NEW_DIR [LATENCY_MS EDGE_CENTS SKEW_CENTS] [--references FILE]");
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
    Pilot pilot(c, fills, microprice, refs.provider());
    std::ifstream specs(root / "markets.jsonl");
    for (std::string line; std::getline(specs, line);)
        pilot.add(parse_spec(Json::parse(line)));
    auto end = play(root, [&](Time t, size_t i, const Event &e) { pilot.on(t, i, e); });
    pilot.advance(end);
    std::ofstream summary(out / "stats.tsv");
    summary.exceptions(std::ios::failbit | std::ios::badbit);
    pilot.report(end, summary);
    std::cout << "equity=" << pilot.pnl() << " killed=" << pilot.killed() << '\n';
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
