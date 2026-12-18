#include "wire.hpp"
#include "check.hpp"
using namespace pm;
int main() {
    Decoder d({{"abc", 0}});
    std::vector<Event> events;
    auto emit = [&](size_t i, Event e) {
        CHECK(i == 0);
        events.push_back(e);
    };
    auto snap = Json::parse(
        R"({"type":"orderbook_snapshot","sid":1,"seq":1,"msg":{"market_ticker":"abc","no_dollars_fp":[["0.6","8.5"]]}})");
    d.k(snap, emit);
    CHECK(events[0].kind == 'S' && events[0].levels.at(0).first == -400000);
    auto delta = Json::parse(
        R"({"type":"orderbook_delta","sid":1,"seq":2,"msg":{"market_ticker":"abc","side":"no","delta_fp":"-1","price_dollars":"0.6"}})");
    d.k(delta, emit);
    CHECK(events.back().levels.at(0).second == -scale);
    delta["seq"] = 4;
    rejects([&] { d.k(delta, emit); });
    auto poly = Json::parse(
        R"({"event_type":"book","asset_id":"abc","bids":[],"asks":[],"seq":0,"epoch":"e"})");
    d.p(poly, emit);
    auto update = Json::parse(
        R"({"event_type":"price_change","price_changes":[{"asset_id":"abc","price":"0.5","size":"8","side":"BUY","seq":2,"epoch":"e"}]})");
    rejects([&] { d.p(update, emit); });
    CHECK(subscribe(true, {"abc"}).at("params").at("channels") ==
          Json::array({"orderbook_delta", "trade"}));
}
