#pragma once
#include "feeds.hpp"
#include <optional>
namespace pm {
using Units = int64_t;
inline constexpr Units scale = 1000000;
Units fixed(const std::string &);
struct Book {
    std::map<Units, Units> bids, asks;
    Units bid() const { return bids.empty() ? 0 : bids.rbegin()->first; }
    Units ask() const { return asks.empty() ? scale : asks.begin()->first; }
    bool valid() const { return bid() > 0 && ask() < scale && ask() > bid(); }
    Units depth() const {
        return valid() ? std::min(bids.rbegin()->second, asks.begin()->second) : 0;
    }
    void set(bool buy, Units price, Units size);
};
struct Print {
    bool buy;
    Units price, size;
    Time exchange;
};
struct Market {
    std::string name, label;
    Book book;
    Time updated = 0;
    std::string epoch;
    int64_t seq = -1;
    int64_t snapshots = 0, changes = 0, gaps = 0, trades = 0;
    Units volume = 0;
    bool synced = false;
    void invalidate();
};
using Observer = std::function<void(Time, const Market &, std::optional<Print>)>;
class Replay {
    Observer notify;
    void trade(Time, Market &, Print);
    void poly(Time, const Json &);

  public:
    std::map<std::string, Market> markets;
    explicit Replay(Observer observer = [](auto, auto &, auto) {}) : notify(std::move(observer)) {}
    void apply(Time, const Json &);
};
} // namespace pm
