#include "check.hpp"
#include <zlib.h>
int main() {
    // Keep the exchange and receipt clocks fixed so the latency boundary is reproducible.
    auto f = gzopen("fixture.gz", "wb");
    CHECK(f);
    CHECK(gzputs(f, R"([1,1700000000000000,["markets",["A"],{"123":"Example"}]]
[1,1700000000000001,["K","A",{"yes_dollars":[["0.40","3"]],"no_dollars":[["0.55","4"]]}]]
[1,1700000000000002,["P",{"event_type":"book","asset_id":"123","bids":[{"price":"0.41","size":"3"}],"asks":[{"price":"0.43","size":"2"}]}]]
[1,1700000000500000,["P",{"event_type":"last_trade_price","asset_id":"123","price":"0.41","size":"4","side":"SELL","timestamp":"1700000000450"}]]
[1,1700000000600000,["T",{"ticker":"A","yes_price_dollars":"0.40","count_fp":"5","taker_book_side":"ask","created_time":"2023-11-14T22:13:20.500000Z"}]]
[1,1700000002500000,null]
)") > 0);
    CHECK(gzclose(f) == Z_OK);
}
