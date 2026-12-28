#pragma once
#include "replay.hpp"
namespace pm {
struct Result {
    Market market;
    size_t samples;
    Units spread, depth;
};
class Scanner {
    struct Series {
        std::vector<Units> spreads, depths;
    };
    std::map<std::string, Series> series;
    Replay replay;
    Time next = 0;

  public:
    Time start = 0;
    int ticks = 0;
    void apply(Time, const Json &);
    void advance(Time);
    std::vector<Result> rank(const std::string &) const;
};
} // namespace pm
