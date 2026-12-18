#pragma once
#include "replay.hpp"
#include <unordered_map>
namespace pm {
using Index = std::unordered_map<std::string, size_t>;
struct Event {
    // Positive prices denote bids or taker buys. Negative prices denote asks or taker sells.
    char kind;
    std::vector<std::pair<Units, Units>> levels{};
    Time exchange = 0;
};
using Emit = std::function<void(size_t, Event)>;
Json subscribe(bool kalshi, const std::vector<std::string> &ids);
class Decoder {
    Index ids;
    std::unordered_map<int, int64_t> seqs;
    std::unordered_map<size_t, std::pair<std::string, int64_t>> cursors;

  public:
    explicit Decoder(Index names) : ids(std::move(names)) {}
    void k(const Json &, const Emit &);
    void p(const Json &, const Emit &);
};
} // namespace pm
