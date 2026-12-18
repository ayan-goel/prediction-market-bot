#include "paper.hpp"
#include "check.hpp"
#include <cmath>
using namespace pm;
struct Join final : Strategy {
    Decision quote(const View &v) override {
        if (v.news || v.position > 0)
            return {};
        return Quote{true, v.book.bid(), 2 * scale};
    }
};
int main() {
    Market m;
    m.name = "K:A";
    m.book.set(true, 400000, 3 * scale);
    m.book.set(false, 500000, 5 * scale);
    m.updated = 100;
    Join join;
    Paper sim({2 * scale, 1.0, 100, 100});
    auto hit = [](Time t, Units n) { return Print{false, 400000, n, t}; };
    sim.step(100, m, {}, join);
    sim.step(150, m, hit(150, 10 * scale), join);
    CHECK(sim.state().position == 0);
    sim.step(200, m, hit(199, 20 * scale), join);
    CHECK(sim.state().position == 0);
    sim.step(250, m, hit(250, 3 * scale), join);
    CHECK(sim.state().position == 0);
    sim.step(300, m, hit(300, scale), join);
    CHECK(sim.state().position == scale);
    CHECK(std::abs(sim.state().fees - 0.004) < 1e-9);
    sim.step(350, m, hit(350, 10 * scale), join);
    CHECK(sim.state().position == 2 * scale);
    m.book.bids.clear();
    m.book.set(true, 10000, scale);
    sim.step(500, m, {}, join);
    CHECK(!sim.state().killed);
    Paper cap({scale, 1.0, 0, 0});
    cap.step(100, m, {}, join);
    cap.step(200, m, Print{false, 10000, 4 * scale, 200}, join);
    CHECK(cap.state().position == 0 && cap.state().rejected > 0);
    Paper loss({2 * scale, 0.005, 0, 0});
    loss.step(100, m, {}, join);
    loss.step(200, m, Print{false, 10000, 3 * scale, 200}, join);
    m.book.bids.clear();
    m.book.set(true, 5000, scale);
    loss.step(300, m, {}, join);
    CHECK(loss.state().killed);
    loss.step(400, m, hit(400, 10 * scale), join);
    CHECK(loss.state().position == 2 * scale);
    Paper news({2 * scale, 1, 0, 0});
    news.step(100, m, {}, join);
    news.step(200, m, {}, join, true);
    news.step(300, m, Print{false, 5000, 3 * scale, 300}, join, true);
    CHECK(news.state().position == 0);
    Paper stale({2 * scale, 1, 0, 0});
    stale.step(100, m, {}, join);
    stale.step(16000000, m, Print{false, 5000, 3 * scale, 16000000}, join);
    CHECK(stale.state().position == 0);
    m.name = "K:B";
    rejects([&] { stale.step(16000001, m, {}, join); });
    Paper manual({});
    manual.kill();
    manual.step(100, m, {}, join);
    CHECK(manual.state().killed);
    rejects([] { LiveOrders{}.submit({true, 10000, scale}); });
}
