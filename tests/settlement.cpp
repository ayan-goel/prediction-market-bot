#include "check.hpp"
#include "pilot.hpp"
#include <cmath>
#include <fstream>
#include <sstream>
using namespace pm;
static std::vector<std::string> columns(std::string text) {
    std::istringstream in(text);
    std::vector<std::string> v;
    for (std::string col; std::getline(in, col, '\t');)
        v.push_back(col);
    return v;
}
int main() {
    std::string root = REPORTS;
    std::ifstream resolutions(root + "/outcomes.tsv"), inventory(root + "/inventory.tsv");
    std::string line;
    std::map<std::string, int> payouts;
    std::getline(resolutions, line);
    while (std::getline(resolutions, line)) {
        auto row = columns(line);
        payouts.emplace(row.at(0), std::stoi(row.at(2)));
    }
    double raw = 0, corrected = 0;
    std::getline(inventory, line);
    auto head = columns(line);
    std::map<std::string, size_t> index;
    for (size_t i = 0; i < head.size(); ++i)
        index[head[i]] = i;
    while (std::getline(inventory, line)) {
        auto row = columns(line);
        Stats a;
        a.position = std::stod(row.at(index.at("position")));
        a.cash = std::stod(row.at(index.at("cash")));
        a.pnl = std::stod(row.at(index.at("pnl")));
        raw += a.pnl;
        if (payouts.contains(row[0])) {
            int p = payouts.at(row[0]);
            apply_payout(a, p);
            CHECK(a.position == 0 && a.cash == a.pnl);
            double once = a.pnl;
            apply_payout(a, p);
            CHECK(a.pnl == once);
            rejects([&] { apply_payout(a, 1 - p); });
        }
        corrected += a.pnl;
    }
    CHECK(payouts.size() == 16 && std::abs(raw + 14.9077) < 1e-7);
    CHECK(std::abs(corrected - 2.9323) < 1e-7);
    std::ostringstream log;
    Controls c;
    c.min_samples = 1;
    c.min_prints = 0;
    c.interval = 1;
    c.latency = 0;
    c.warmup = 0;
    Pilot pilot(c, log);
    pilot.add({"K:a", 100000, 1, 0, true});
    Event book{'S', {{400000, scale}, {-600000, scale}}};
    pilot.on(1, 0, book);
    pilot.advance(1000001);
    pilot.on(2000000, 0, {'T', {{-400000, 6 * scale}}, 2000000});
    CHECK(pilot.stats(0).position == 5);
    rejects([&] { pilot.on(3000000, 0, {'Y', {}, 3100000}); });
    pilot.on(3000000, 0, {'Y', {}, 2900000});
    pilot.on(3000001, 0, book);
    pilot.on(4000000, 0, {'G'});
    CHECK(pilot.pnl() == 3 && pilot.stats(0).outcome == 1 && pilot.reserved() == 0);
}
