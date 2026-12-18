#include "pilot.hpp"
#include "check.hpp"
#include <cmath>
#include <sstream>
using namespace pm;
int main() {
    CHECK(std::abs(maker_fee(.0175, .5, 1, true) - .0044) < 1e-9);
    CHECK(maker_fee(0, .5, 1, true) == 0);
    CHECK(maker_fee(0, .457, 2.345156, false) == 0);
    std::ostringstream log;
    Controls c;
    c.order = 5;
    c.per_market = 5;
    c.total = 5;
    c.warmup = 0;
    c.min_prints = 0;
    c.min_samples = 1;
    c.latency = 100000;
    c.loss = .1;
    c.interval = 1;
    Pilot run(c, log);
    Spec a{"K:a", 100000, 1, 0, true};
    run.add(a);
    run.add({"P:b", 100000, 5, 0, true});
    Event book{'S', {{470000, scale}, {-530000, scale}}};
    run.on(1000000, 0, book);
    run.on(1000000, 1, book);
    run.advance(2000000);
    CHECK(run.reserved() <= 5 && run.reserved() > 0);
    auto hit = [](Time t, int n) { return Event{'T', {{-470000, n * scale}}, t}; };
    run.on(2050000, 0, hit(2050000, 9));
    CHECK(run.stats(0).fills == 0);
    run.on(2200000, 0, hit(2200000, 1));
    CHECK(run.stats(0).fills == 0);
    run.on(2300000, 0, hit(2300000, 2));
    CHECK(run.stats(0).position == 2 && run.stats(1).position == 0);
    run.on(2400000, 0, {'U', {{470000, 0}, {350000, scale}}});
    CHECK(run.killed());
    run.on(2500000, 0, hit(2500000, 9));
    CHECK(run.stats(0).position == 2);
    run.advance(64000000);
    CHECK(run.stats(0).mark[2].n == 1 && run.stats(0).mark[2].move < 0);
    Pilot near(c, log);
    a.expiry = 300;
    near.add(a);
    near.on(1000000, 0, book);
    near.advance(2000000);
    CHECK(near.reserved() == 0);
    Pilot gap(c, log);
    a.expiry = 100000;
    gap.add(a);
    gap.on(1000000, 0, book);
    gap.advance(2000000);
    gap.on(2300000, 0, {'G'});
    gap.on(2500000, 0, hit(2500000, 9));
    CHECK(gap.stats(0).fills == 0 && gap.stats(0).gaps == 1);
}
