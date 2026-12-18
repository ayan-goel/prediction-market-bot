#include "replay.hpp"
#include "check.hpp"
using namespace pm;
int main() {
    Replay r;
    r.apply(1, Json::parse(R"(["markets",["A"],{"123":"Example"}])"));
    r.apply(2,
            Json::parse(
                R"(["K","A",{"yes_dollars":[["0.3300","20.50"]],"no_dollars":[["0.6200","5"]]}])"));
    auto &k = r.markets.at("K:A");
    CHECK(k.book.bid() == 330000 && k.book.ask() == 380000 && k.book.depth() == 5000000);
    r.apply(
        3,
        Json::parse(
            R"(["T",{"ticker":"A","yes_price_dollars":"0.33","count_fp":"2","taker_book_side":"ask","created_time":"2026-12-18T18:20:32.55Z"}])"));
    CHECK(k.volume == 2000000 && k.trades == 1);
    auto snap = Json::parse(
        R"(["P",{"event_type":"book","asset_id":"123","epoch":"x","seq":41,"bids":[{"price":"0.1","size":"30"}],"asks":[{"price":"0.91","size":"10"}]}])");
    r.apply(4, snap);
    auto delta = Json::parse(
        R"(["P",{"event_type":"price_change","price_changes":[{"asset_id":"123","epoch":"x","seq":42,"price":"0.1","size":"0","side":"BUY"},{"asset_id":"124"}]}])");
    auto &p = r.markets.at("P:123");
    CHECK(p.book.valid());
    r.apply(5, delta);
    CHECK(!p.book.valid());
    auto &update = delta[1]["price_changes"][0];
    update["size"] = "1.23123";
    update["seq"] = 43;
    r.apply(6, delta);
    CHECK(p.book.depth() == 1231230);
    update["seq"] = 45;
    r.apply(7, delta);
    CHECK(!p.book.valid() && p.gaps == 1);
    snap[1]["seq"] = 46;
    r.apply(8, snap);
    CHECK(p.book.valid());
    r.apply(9, Json::parse(R"(["gap","P","","timeout"])"));
    CHECK(!p.book.valid() && k.book.valid());
    rejects([&] {
        r.apply(
            10,
            Json::parse(
                R"(["P",{"event_type":"last_trade_price","side":"BUY","price":"0.2","size":"5","asset_id":"123","timestamp":"9223372036854775807"}])"));
    });
    rejects([] { fixed("-1"); });
    rejects([] { fixed("0.0000001"); });
}
