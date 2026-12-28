#include "scan.hpp"
namespace pm {
void Scanner::apply(Time t, const Json &event) {
    if (!next) {
        start = t;
        next = t + 1000000;
    }
    advance(t);
    replay.apply(t, event);
}
void Scanner::advance(Time t) {
    if (!next || t - start > 90000000000LL)
        throw std::runtime_error("bad capture duration");
    // Sample once per second so a burst of updates has no extra weight. Exclude books silent
    // for 15 seconds, long enough for several ordinary Kalshi polls at the default universe size.
    while (next <= t) {
        for (auto &[key, m] : replay.markets) {
            if (!m.book.valid() || next - m.updated > 15000000)
                continue;
            auto &samples = series[key];
            samples.spreads.push_back(m.book.ask() - m.book.bid());
            samples.depths.push_back(m.book.depth());
        }
        ++ticks;
        next += 1000000;
    }
}
static Units median(std::vector<Units> v) {
    // A fleeting wide quote can dominate a mean. Use the central pair for even samples.
    if (v.empty())
        return 0;
    std::sort(v.begin(), v.end());
    auto a = v[(v.size() - 1) / 2], b = v[v.size() / 2];
    return a + (b - a) / 2;
}
std::vector<Result> Scanner::rank(const std::string &metric) const {
    if (metric != "spread" && metric != "depth" && metric != "volume")
        throw std::invalid_argument("unknown ranking");
    std::vector<Result> rows;
    for (auto &[id, m] : replay.markets) {
        if (!series.contains(id)) {
            rows.push_back({m, 0, 0, 0});
            continue;
        }
        auto &s = series.at(id);
        rows.push_back({m, s.spreads.size(), median(s.spreads), median(s.depths)});
    }
    std::stable_sort(rows.begin(), rows.end(), [&](auto &a, auto &b) {
        if (metric == "volume" && a.market.volume != b.market.volume)
            return a.market.volume > b.market.volume;
        if (metric == "depth" && a.depth != b.depth)
            return a.depth > b.depth;
        return std::tie(a.spread, a.depth, a.market.volume) >
               std::tie(b.spread, b.depth, b.market.volume);
    });
    return rows;
}
} // namespace pm
