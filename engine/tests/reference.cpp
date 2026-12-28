#include "reference.hpp"
#include "check.hpp"
#include "pilot.hpp"
#include <fstream>
#include <sstream>
using namespace pm;
int main() {
    std::string file = "reference.tsv";
    {
        std::ofstream f(file);
        f << "2000000\t4000000\tK:A\t0.8\tfixture\t3\n";
    }
    ReferenceTape tape(file);
    CHECK(!tape.at("K:A", 1999999) && !tape.at("K:B", 2000000));
    CHECK(tape.at("K:A", 2000000) == .8 && !tape.at("K:A", 4000000));
    {
        std::ofstream f(file, std::ios::app);
        f << "5000000\t6000000\tK:A\t0.2\tfixture";
    }
    tape.refresh();
    CHECK(!tape.at("K:A", 5100000));
    {
        std::ofstream f(file, std::ios::app);
        f << "\t3\n";
    }
    tape.refresh();
    CHECK(tape.at("K:A", 5100000) == .2 && tape.at("K:A", 2500000) == .8);
    Controls c;
    c.warmup = 0;
    c.interval = 1;
    c.latency = 0;
    c.min_prints = 0;
    c.min_samples = 1;
    auto provider = [&](const std::string &id, Time t) { return tape.at(id, t); };
    std::ostringstream out;
    Pilot p(c, out, microprice, provider);
    p.add({"K:A", 100000, 1, 0, true});
    p.on(1000000, 0, {'S', {{400000, scale}, {-600000, scale}}});
    p.advance(2000000);
    CHECK(p.stats(0).quotes == 1);
    p.on(2500000, 0, {'T', {{600000, 10 * scale}}, 2500000});
    CHECK(p.stats(0).fills == 0);
    p.on(2600000, 0, {'T', {{-400000, 10 * scale}}, 2600000});
    CHECK(p.stats(0).position == 5);
    p.advance(4000000);
    CHECK(p.reserved() == 5);
    {
        std::ofstream f(file, std::ios::app);
        f << "6000000\t7000000\tK:A\t1.5\tfixture\t1\n";
    }
    rejects([&] { tape.refresh(); });
    std::remove(file.c_str());
}
