#include "check.hpp"
#include "pilot.hpp"
#include <sstream>
using namespace pm;
int main() {
    Controls cfg;
    cfg.warmup = 10;
    cfg.interval = 1;
    cfg.min_samples = 1;
    cfg.min_prints = 1;
    cfg.latency = 0;
    cfg.slots = 1;
    cfg.policy = Policy::flow;
    std::ostringstream log;
    Pilot p(cfg, log);
    p.add({"K:quiet", 100000, 1, 0, true});
    p.add({"K:active", 100000, 1, 0, true});
    for (int i = 0; i < 2; ++i)
        p.on(1, i, {'S', {{450000, 10 * scale}, {-550000, 10 * scale}}});
    p.on(2000000, 0, {'T', {{-460000, 200 * scale}}, 2000000});
    p.on(3000000, 1, {'T', {{-450000, 5 * scale}}, 3000000});
    p.advance(10000001);
    CHECK(!p.stats(0).quotes && p.stats(1).quotes == 2);
    p.on(45000000, 1, {'T', {{-450000, 25 * scale}}, 45000000});
    CHECK(!p.stats(1).fills);
    CHECK(std::abs(toxic_cost({10, -.15, 0}) - .0075) < 1e-9);
    CHECK(toxic_cost({10, .03, 0}) == 0);
    CHECK(toxic_cost({0, 0, 0}) == 0);
    CHECK(exit_bias(0, 90000000) == 0);
    CHECK(exit_bias(5, 90000000) > 0 && exit_bias(-5, 90000000) < 0);
    CHECK(exit_bias(5, 90000000) > exit_bias(5, 1000000));
    rejects([] { policy("invalid"); });
    CHECK(!stable_market(3, 2, 8, .01, .02));
    CHECK(!stable_market(3, 4, 8, .02, .02));
    CHECK(stable_market(4, 3, 8, .01, .02));
    CHECK(policy("selective") == Policy::selective);
}
