#include "scan.hpp"
#include <iomanip>
#include <iostream>
using namespace pm;
int main(int argc, char **argv) try {
    if (argc < 2 || argc > 3)
        throw std::invalid_argument("usage: scan TAPE.gz [spread|depth|volume]");
    Scanner scan;
    auto end = read(argv[1], [&](Time t, const Json &e) { scan.apply(t, e); });
    scan.advance(end);
    auto rows = scan.rank(argc == 3 ? argv[2] : "spread");
    std::cerr << "start_us=" << scan.start << " end_us=" << end << " sample_seconds=" << scan.ticks
              << "\n";
    std::cout << "venue\tcontract\tspread_"
                 "cents\tdepth\tvolume\tseconds\tsnapshots\tupdates\tprints\tgaps\tid\n"
              << std::fixed << std::setprecision(6);
    for (auto &row : rows) {
        auto &m = row.market;
        std::cout << (m.name.starts_with("K:") ? "Kalshi" : "Polymarket") << '\t' << m.label
                  << '\t';
        if (row.samples)
            std::cout << row.spread / 10000.0 << '\t' << row.depth / double(scale);
        else
            std::cout << "NA\tNA";
        std::cout << '\t' << m.volume / double(scale) << '\t' << row.samples << '\t' << m.snapshots
                  << '\t' << m.changes << '\t' << m.trades << '\t' << m.gaps << '\t' << m.name
                  << '\n';
    }
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
