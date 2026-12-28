#pragma once
#include "tape.hpp"
#include <map>
namespace pm {
using Labels = std::map<std::string, std::string>;
std::vector<std::string> kalshi_ids(const Json &, size_t);
Labels poly_ids(const Json &, size_t);
Time trade_time(const std::string &);
class TradeWindow {
    Time floor;
    std::map<std::string, Time> ids;

  public:
    explicit TradeWindow(Time start) : floor(start) {}
    bool accept(const Json &);
    Time since() const { return floor / 1000000; }
    void advance(Time request_time);
};
} // namespace pm
