#include "scan.hpp"
#include "check.hpp"
using namespace pm;
int main() {
    Scanner scan;
    scan.apply(1, Json::parse(R"(["markets",["A","B"],{}])"));
    auto k =
        Json::parse(R"(["K","A",{"yes_dollars":[["0.33","20.50"]],"no_dollars":[["0.62","5"]]}])");
    scan.apply(2, k);
    k[1] = "B";
    k[2]["no_dollars"][0] = {"0.61", "2"};
    scan.apply(3, k);
    k[2]["no_dollars"][0] = {"0.1", "1"};
    scan.apply(3100000, k);
    scan.apply(4100000, Json::parse(R"(["gap","K","B","network"])"));
    scan.advance(20000001);
    auto rows = scan.rank("spread");
    CHECK(rows.size() == 2 && rows.front().market.label == "B");
    CHECK(rows[0].samples == 4 && rows[0].spread == 60000);
    CHECK(rows[1].samples == 15 && rows[1].depth == 5000000);
    CHECK(scan.rank("depth")[0].market.label == "A");
    rejects([&] { scan.rank("bad"); });
}
