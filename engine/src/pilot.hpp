#pragma once
#include "reference.hpp"
#include "wire.hpp"
#include <array>
#include <deque>
#include <ostream>
#include <set>
namespace pm {
struct DepthError : std::runtime_error {
    using std::runtime_error::runtime_error;
};
struct Spec {
    std::string id;
    Time expiry;
    double minimum, maker;
    bool main;
};
Spec parse_spec(const Json &);
enum class Policy { baseline, flow, protected_flow, inventory, selective };
Policy policy(std::string_view name);
struct Controls {
    Policy policy = Policy::baseline;
    double order = 5, per_market = 10, total = 100, loss = 10, shock = .04, min_edge = .0025,
           skew = .002;
    Time latency = 250000, warmup = 180, expiry_buffer = 3600, interval = 10;
    int min_prints = 5, min_samples = 6, slots = 20;
};
double maker_fee(double coefficient, double price, double quantity, bool kalshi, bool buy = true);
struct Mark {
    int64_t n = 0;
    double move = 0, net = 0;
};
bool stable_market(int64_t, int64_t, int64_t, double, double);
double toxic_cost(const Mark &);
double exit_bias(double position, Time age);
struct Stats {
    int64_t books = 0, changes = 0, gaps = 0, trades = 0, fills = 0, quotes = 0, samples = 0,
            eligible = 0;
    double volume = 0, position = 0, cash = 0, fees = 0, pnl = 0, filled = 0;
    int outcome = -1;
    std::array<Mark, 3> mark{}, proxy{};
};
void apply_payout(Stats &, int);
struct Signal {
    const Book &book;
    double position;
    std::optional<double> reference = {}, hedge = {};
};
using FairValue = std::function<double(const Signal &)>;
double microprice(const Signal &);
class Pilot {
    struct Order {
        Units price = 0, ahead = 0, left = 0;
        Time arrive = 0, cancel = 0;
        bool active = false;
    };
    struct State {
        Spec spec;
        Book book;
        Stats stats;
        std::map<int, int> spreads, depths;
        std::array<Order, 2> orders{};
        Time paused = 0, previous = 0, updated = 0, last_touch = 0, position_since = 0;
        std::array<Mark, 2> sides{};
        double pressure = 0, absolute_move = 0;
        Units entry_limit = 0;
        double anchor = 0;
        int generation = 0;
        bool synced = false, selected = false;
        double risk() const;
        double mid() const { return (book.bid() + book.ask()) / (2. * scale); }
    };
    struct Follow {
        Time at;
        size_t i;
        int generation;
        double mid, price, cost;
        int sign;
        bool actual;
    };
    Controls cfg;
    FairValue fair;
    PriceSource reference;
    std::ostream &ledger;
    std::deque<State> states;
    std::array<std::deque<Follow>, 3> pending;
    std::set<size_t> hot;
    Time start = 0, next = 0, rank_at = 0;
    double exposure = 0, equity = 0;
    bool halted = false;
    bool eligible(const State &, Time) const;
    void rank(Time);
    void quote(Time, size_t);
    void track(Time, size_t, int, double, double, bool);
    void settle(Time);
    void match(Time, size_t, const Event &);
    void mark(State &);
    void reprice(Time, State &);

  public:
    Pilot(Controls, std::ostream &, FairValue = microprice, PriceSource = {});
    void add(Spec);
    void advance(Time);
    void on(Time, size_t, const Event &);
    void kill();
    double reserved() const { return exposure; }
    double pnl() const { return equity; }
    bool killed() const { return halted; }
    const Stats &stats(size_t i) const { return states.at(i).stats; }
    std::optional<std::pair<double, int>> midpoint(size_t i, Time t) const {
        const auto &s = states.at(i);
        if (!eligible(s, t))
            return {};
        return std::pair{s.mid(), s.generation};
    }
    void report(Time, std::ostream &) const;
};
} // namespace pm
