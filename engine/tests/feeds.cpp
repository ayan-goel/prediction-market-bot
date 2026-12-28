#include "feeds.hpp"
#include "check.hpp"
using namespace pm;
int main() {
    auto k = Json::parse(R"([{"ticker":"KXMVE-X"},{"ticker":"B"},{"ticker":"A"},{"ticker":"B"}])");
    CHECK(kalshi_ids(k, 1).at(0) == "B");
    auto p = Json::parse(
        R"([{"slug":"coin","outcomes":["Up","Down"],"clobTokenIds":["123","124"],"bestBid":0.4,"bestAsk":0.6,"acceptingOrders":true}])");
    CHECK(poly_ids(p, 1).at("123") == "coin / Up");
    p[0]["clobTokenIds"] = "[\"123\",\"124\"]";
    CHECK(poly_ids(p, 1).size() == 1);
    p[0]["bestBid"] = nullptr;
    CHECK(poly_ids(p, 1).empty());
    TradeWindow w(1700000000123456);
    auto a = Json::parse(R"({"trade_id":"a","created_time":"2023-11-14T22:13:20.123456Z"})");
    CHECK(w.accept(a));
    CHECK(!w.accept(a));
    a["trade_id"] = "b";
    a["created_time"] = "2023-11-14T22:13:20.12345Z";
    CHECK(!w.accept(a));
    a["created_time"] = "2023-11-14T22:13:23Z";
    CHECK(w.accept(a));
    w.advance(1700000013500000);
    CHECK(w.since() == 1700000003);
    CHECK(!w.accept(a));
}
