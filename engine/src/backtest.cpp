#include "paper.hpp"
#include <iomanip>
#include <iostream>
using namespace pm;
namespace {
// A one-contract round trip exercises both sides without assuming an external valuation.
struct JoinTouch final : Strategy {
    Decision quote(const View &v) override {
        if (v.position > 0)
            return Quote{false, v.book.ask(), v.position};
        return Quote{true, v.book.bid(), scale};
    }
};
} // namespace
int main(int argc, char **argv) try {
    if (argc != 3)
        throw std::invalid_argument("usage: backtest TAPE.gz ID_FROM_SCAN");
    std::string id = argv[2];
    Paper paper({});
    JoinTouch baseline;
    Replay replay([&](Time t, const Market &m, std::optional<Print> print) {
        if (m.name == id)
            paper.step(t, m, print, baseline);
    });
    auto end = read(argv[1], [&](Time t, const Json &row) { replay.apply(t, row); });
    if (!replay.markets.contains(id))
        throw std::invalid_argument("unknown market ID");
    auto &m = replay.markets.at(id);
    auto &state = paper.state();
    std::cout << std::fixed << std::setprecision(6) << "paper " << m.label
              << " fills=" << state.fills << " position=" << state.position / double(scale)
              << " fees=" << state.fees << " cash=" << state.cash << " marked_equity=";
    if (state.position && (!m.book.valid() || end - m.updated > 15000000 || state.killed))
        std::cout << "NA";
    else
        std::cout << state.equity;
    std::cout << " killed=" << std::boolalpha << state.killed << " gaps=" << m.gaps << '\n';
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
