#include "pilot.hpp"
#include <algorithm>
#include <cmath>
#include <iomanip>
namespace pm {
constexpr Time sec = 1000000;
static double units(Units v) {
    return double(v) / scale;
}
Spec parse_spec(const Json &m) {
    Spec s{m.at("id"), m.at("expiry"), m.at("minimum"),
           m.at("maker").is_null() ? -1. : m.at("maker").get<double>(), m.at("main")};
    if (!(s.id.starts_with("P:") || s.id.starts_with("K:")) || s.id.size() <= 2 || s.minimum <= 0 ||
        s.maker > 1)
        throw std::runtime_error("invalid manifest");
    return s;
}
double maker_fee(double rate, double p, double q, bool k, bool buy) {
    if (rate < 0)
        throw std::invalid_argument("unknown fee schedule");
    if (!k)
        return 0;
    // Direct-member Kalshi fills align signed balance changes to $0.0001. Ignore partial-fill
    // rounding refunds conservatively. The model fee itself rounds up to a microdollar.
    double fee = std::ceil(rate * p * (1 - p) * q * 1e6 - 1e-9) / 1e6;
    double revenue = (buy ? -1 : 1) * p * q;
    return std::max(0., revenue - std::floor((revenue - fee) * 10000 + 1e-8) / 10000);
}
Policy policy(std::string_view name) {
    if (name == "baseline")
        return Policy::baseline;
    if (name == "flow")
        return Policy::flow;
    if (name == "protected")
        return Policy::protected_flow;
    if (name == "inventory")
        return Policy::inventory;
    if (name == "selective")
        return Policy::selective;
    throw std::invalid_argument("unknown policy");
}
bool stable_market(int64_t buys, int64_t sells, int64_t completed, double movement, double half) {
    // A single outsized print cannot qualify a market. Require two-way flow and
    // compare absolute midpoint movement to the gross reward for a passive fill.
    return buys >= 3 && sells >= 3 && completed >= 5 && movement < half;
}
double toxic_cost(const Mark &move) {
    // Ten neutral observations shrink noisy side-specific costs. Never subsidize
    // a quote for a favorable move, and never use a markout before its horizon.
    return std::max(0., -move.move / (move.n + 10.));
}
double exit_bias(double position, Time age) {
    // Reduce-only quotes lean another cent per minute of exposure, capped at two
    // cents. Never move the actual quote through the opposite side.
    if (!position)
        return 0;
    return std::copysign(std::clamp(age / (60. * sec) * .01, 0., .02), position);
}
static double decay(Time age) {
    // A five-minute half-life weights recent traded liquidity over old volume.
    return std::exp2(-age / (300. * sec));
}
double microprice(const Signal &v) {
    if (v.reference)
        return *v.reference;
    double b = v.book.bids.rbegin()->second, a = v.book.asks.begin()->second;
    return (units(v.book.bid()) * a + units(v.book.ask()) * b) / (a + b);
}
Pilot::Pilot(Controls c, std::ostream &out, FairValue f, PriceSource ref)
    : cfg(c), fair(std::move(f)), reference(std::move(ref)), ledger(out) {
    if (!(c.order > 0 && c.order <= c.per_market && c.per_market <= c.total && c.total <= 1e6 &&
          c.loss > 0 && c.interval > 0 && c.latency >= 0 && c.slots > 0 && c.shock > 0 &&
          c.min_edge >= 0 && c.skew >= 0))
        throw std::invalid_argument("invalid paper controls");
    ledger << "us\tindex\tquantity\tprice\tfee\tposition\tcash\n" << std::setprecision(12);
}
void Pilot::add(Spec s) {
    states.emplace_back().spec = std::move(s);
}
double Pilot::State::risk() const {
    // Reserve the worst reachable position, including both in-flight and cancel-pending quotes.
    return std::max({std::abs(stats.position), stats.position + units(orders[0].left),
                     -stats.position + units(orders[1].left)});
}
bool Pilot::eligible(const State &s, Time t) const {
    return s.spec.main && s.spec.expiry > t / sec + cfg.expiry_buffer && s.spec.maker >= 0 &&
           s.synced && s.book.valid() && s.spec.minimum <= cfg.order;
}
static double median(const std::map<int, int> &hist, int64_t n) {
    if (!n)
        return 0;
    int64_t count = 0;
    for (auto [value, freq] : hist)
        if ((count += freq) * 2 >= n)
            return value;
    throw std::logic_error("invalid histogram");
}
void Pilot::rank(Time t) {
    std::vector<std::pair<double, size_t>> scores;
    for (size_t i = 0; i < states.size(); ++i) {
        auto &s = states[i];
        s.selected = false;
        auto &a = s.stats;
        if (!eligible(s, t) || a.eligible < cfg.min_samples || a.trades < cfg.min_prints)
            continue;
        if (reference && !reference(s.spec.id, t))
            continue;
        // Use completed observations only. Penalize queues that dwarf actual print flow and
        // shrink short histories toward zero by adding five neutral observations.
        double half = median(s.spreads, a.eligible) / (2. * scale);
        auto &m = a.proxy[2];
        if (cfg.policy == Policy::selective) {
            if (!stable_market(s.sides[0].n, s.sides[1].n, m.n,
                               s.absolute_move / std::max<int64_t>(1, m.n), half))
                continue;
            s.entry_limit = std::llround(4 * half * scale);
        }
        double edge = half - s.spec.maker * .25 + std::min(0., m.move / (m.n + 5.));
        if (edge < cfg.min_edge)
            continue;
        auto depth = std::exp2(median(s.depths, a.eligible) / 16.);
        auto score = edge * std::sqrt(1. + a.trades) * std::min(1., (1 + a.volume) / depth);
        if (cfg.policy != Policy::baseline) {
            if (!s.last_touch || t - s.last_touch > 300 * sec || t - s.updated > 30 * sec)
                continue;
            auto pressure = s.pressure * decay(t - s.last_touch);
            // Cap the spread reward at five cents. Extremely wide, inactive books
            // dominated the old selection even when no trades reached the touch.
            score = std::min(edge, .025) * std::sqrt(pressure);
        }
        scores.emplace_back(-score, i);
    }
    std::sort(scores.begin(), scores.end());
    for (size_t n = 0; n < std::min(size_t(cfg.slots), scores.size()); ++n) {
        auto i = scores[n].second;
        states[i].selected = true;
        hot.insert(i);
    }
    rank_at = t + 300 * sec;
}
void Pilot::reprice(Time t, State &s) {
    for (size_t side = 0; side < 2; ++side) {
        auto &o = s.orders[side];
        if (!o.left)
            continue;
        if (o.cancel && t >= o.cancel) {
            o = {};
            continue;
        }
        if (!o.active && t >= o.arrive) {
            auto &levels = side ? s.book.asks : s.book.bids;
            // Reject a stale arrival instead of assuming execution at a newly marketable price.
            if (!s.book.valid() || (side ? s.book.ask() : s.book.bid()) != o.price) {
                o = {};
                continue;
            }
            o.active = true;
            o.ahead = levels.at(o.price);
        }
    }
}
void Pilot::quote(Time t, size_t i) {
    auto &s = states[i];
    auto before = s.risk();
    reprice(t, s);
    // An idle book can retain its last mark but cannot grant simulated priority.
    bool fresh = s.updated && t - s.updated <= 30 * sec;
    if (!fresh || !s.book.valid())
        s.orders = {};
    bool ok = !halted && fresh && eligible(s, t) && t >= s.paused;
    auto position = s.stats.position;
    auto ref = reference ? reference(s.spec.id, t) : std::optional<double>{};
    // External mode must never silently substitute a midpoint when a reference goes stale.
    ok = ok && (!reference || ref.has_value());
    double value = ok ? fair({s.book, position, ref}) - cfg.skew * position : 0;
    if (cfg.policy >= Policy::inventory)
        value -= exit_bias(position, t - s.position_since);
    for (size_t side = 0; side < 2; ++side) {
        auto &o = s.orders[side];
        Units px = side ? s.book.ask() : s.book.bid();
        double margin = side ? units(px) - value : value - units(px);
        bool reduce = side ? position > 0 : position < 0;
        if (!reduce && cfg.policy >= Policy::protected_flow)
            margin -= toxic_cost(s.sides[side]);
        bool want = ok && (s.selected || reduce) && (reduce || !position) &&
                    margin >= cfg.min_edge + s.spec.maker * units(px) * (1 - units(px));
        if (!reduce && cfg.policy == Policy::selective &&
            s.book.ask() - s.book.bid() > s.entry_limit)
            want = false;
        if (o.left) {
            if (!o.cancel && (!want || o.price != px))
                o.cancel = t + cfg.latency;
        } else if (want) {
            double q = reduce ? std::min(cfg.order, std::abs(position)) : cfg.order;
            if (q < s.spec.minimum)
                continue;
            o = {px, 0, Units(std::llround(q * scale)), t + cfg.latency, 0, false};
            if (s.risk() > cfg.per_market + 1e-8 || exposure - before + s.risk() > cfg.total + 1e-8)
                o = {};
            else
                ++s.stats.quotes;
        }
    }
    exposure += s.risk() - before;
}
void Pilot::track(Time t, size_t i, int sign, double price, double cost, bool actual) {
    auto &s = states[i];
    for (int h = 0; h < 3; ++h)
        pending[h].push_back({t + std::array{1, 10, 60}[h] * sec, i, s.generation, s.mid(), price,
                              cost, sign, actual});
}
void Pilot::settle(Time t) {
    for (int h = 0; h < 3; ++h) {
        auto &queue = pending[h];
        while (!queue.empty() && queue.front().at <= t) {
            auto f = queue.front();
            queue.pop_front();
            auto &s = states[f.i];
            // Use the last book known at the horizon. Discard missing intervals across a resync.
            if (!s.book.valid() || f.generation != s.generation || f.at / sec >= s.spec.expiry)
                continue;
            auto &m = (f.actual ? s.stats.mark : s.stats.proxy)[h];
            ++m.n;
            m.move += f.sign * (s.mid() - f.mid);
            m.net += f.sign * (s.mid() - f.price) - f.cost;
            if (h == 2 && !f.actual)
                s.absolute_move += std::abs(s.mid() - f.mid);
            if (h == 1 && !f.actual) {
                auto &side = s.sides[f.sign > 0 ? 0 : 1];
                ++side.n;
                side.move += f.sign * (s.mid() - f.mid);
            }
        }
    }
}
void Pilot::match(Time t, size_t i, const Event &event) {
    auto &s = states[i];
    auto &a = s.stats;
    auto [px, n] = event.levels.at(0);
    if (n <= 0)
        return;
    ++a.trades;
    a.volume += units(n);
    bool buy = px < 0;
    px = std::abs(px);
    int sign = buy ? 1 : -1;
    if (!s.book.valid() || event.exchange > t + sec || event.exchange < t - 2 * sec)
        return;
    auto touch = buy ? s.book.bid() : s.book.ask();
    if (eligible(s, t) && (buy ? px <= touch : px >= touch)) {
        // Estimate queue depletion from opposing prints, with one queue per print
        // as the upper bound. A trade inside the spread cannot clear our quote.
        auto depth = buy ? s.book.bids.rbegin()->second : s.book.asks.begin()->second;
        s.pressure = s.pressure * decay(t - s.last_touch) +
                     std::min(1., units(n) / (units(depth) + cfg.order));
        s.last_touch = t;
        track(t, i, sign, units(touch),
              maker_fee(s.spec.maker, units(touch), cfg.order, s.spec.id[0] == 'K', buy) /
                  cfg.order,
              false);
    }
    auto &o = s.orders[buy ? 0 : 1];
    if (reference && o.active && !reference(s.spec.id, t))
        return;
    if (halted || !o.active || event.exchange < o.arrive || (buy ? px > o.price : px < o.price))
        return;
    // Book cancellations never improve FIFO rank. A trade through the quote clears the queue.
    if (px != o.price)
        o.ahead = 0;
    auto burned = std::min(n, o.ahead);
    o.ahead -= burned;
    auto filled = std::min(o.left, n - burned);
    if (!filled)
        return;
    auto p = units(o.price), q = units(filled);
    auto fee = maker_fee(s.spec.maker, p, q, s.spec.id[0] == 'K', buy);
    if (!a.position || a.position * (a.position + sign * q) < 0)
        s.position_since = t;
    a.position += sign * q;
    a.cash -= sign * q * p + fee;
    a.fees += fee;
    ++a.fills;
    a.filled += q;
    if (std::abs(a.position) < 1e-9)
        a.position = 0;
    ledger << t << '\t' << i << '\t' << sign * q << '\t' << p << '\t' << fee << '\t' << a.position
           << '\t' << a.cash << '\n';
    track(t, i, sign, p, fee / q, true);
    o.left -= filled;
    if (!o.left)
        o = {};
}
void apply_payout(Stats &account, int result) {
    // A payout replaces the exit mark. Signed inventory debits shorts and credits longs.
    // Duplicate receipts after reconnect must not move cash a second time.
    if (result != 0 && result != 1)
        throw std::invalid_argument("invalid binary payout");
    if (account.outcome == result)
        return;
    if (account.outcome != -1)
        throw std::logic_error("conflicting verified result");
    account.cash += account.position * result;
    account.pnl = account.cash;
    account.position = 0;
    account.outcome = result;
}
void Pilot::mark(State &s) {
    auto &a = s.stats;
    // Missing, crossed and one-sided books supply no trustworthy new exit mark. Preserve
    // the last complete valuation and the position limit until a fresh book or verified payout.
    if (a.position && (!s.synced || !s.book.valid()))
        return;
    auto p = units(a.position >= 0 ? s.book.bid() : s.book.ask());
    auto value = a.cash + a.position * p;
    equity += value - a.pnl;
    a.pnl = value;
}
void Pilot::kill() {
    // A kill is terminal for this trading day, including any pending entries.
    halted = true;
    exposure = 0;
    for (auto &s : states) {
        s.orders = {};
        exposure += s.risk();
    }
}
void Pilot::advance(Time t) {
    if (!start) {
        start = t;
        next = t + cfg.interval * sec;
        rank_at = t + cfg.warmup * sec;
    }
    settle(t);
    if (t < next)
        return;
    next += cfg.interval * sec;
    for (auto &s : states) {
        if (!s.synced || !s.book.valid())
            continue;
        ++s.stats.samples;
        if (!eligible(s, t))
            continue;
        ++s.stats.eligible;
        ++s.spreads[s.book.ask() - s.book.bid()];
        // 16 logarithmic bins per octave bound memory across hundreds of thousands of books.
        ++s.depths[int(std::round(16 * std::log2(units(s.book.depth()))))];
    }
    if (!halted && t >= rank_at)
        rank(t);
    for (auto it = hot.begin(); it != hot.end();) {
        auto &s = states[*it];
        quote(t, *it);
        if (!s.selected && !s.risk())
            it = hot.erase(it);
        else
            ++it;
    }
}
void Pilot::on(Time t, size_t i, const Event &e) {
    advance(t);
    if (e.kind == 'X') {
        kill();
        return;
    }
    auto &s = states.at(i);
    if (e.kind == 'Y' || e.kind == 'N') {
        if (e.exchange <= 0 || e.exchange > t || !e.levels.empty())
            throw std::invalid_argument("invalid result timestamp or payload");
        auto risk = s.risk(), prior = s.stats.pnl;
        apply_payout(s.stats, e.kind == 'Y');
        // Terminal even after the loss stop. Delayed book messages cannot reopen the position.
        s.orders = {};
        s.selected = false;
        s.synced = false;
        s.book = {};
        hot.erase(i);
        equity += s.stats.pnl - prior;
        exposure -= risk;
        if (!halted && equity <= -cfg.loss)
            kill();
        return;
    }
    if (s.stats.outcome != -1)
        return;
    // A delta below zero means our snapshot is incomplete. Reject it before any paper
    // transition so reconnecting and replaying the ensuing gap yield the same state.
    if (e.kind == 'D' && s.synced) {
        auto [p, q] = e.levels.at(0);
        const auto &levels = p > 0 ? s.book.bids : s.book.asks;
        auto it = levels.find(std::abs(p));
        auto prior = it == levels.end() ? 0 : it->second;
        if (q < -prior || q > INT64_MAX - prior)
            throw DepthError("inconsistent depth");
    }
    auto before = s.risk();
    if (t - s.updated > 30 * sec || !s.book.valid())
        s.orders = {};
    reprice(t, s);
    if (e.kind == 'G') {
        s.updated = 0;
        s.last_touch = 0;
        s.pressure = 0;
        ++s.stats.gaps;
        ++s.generation;
        s.synced = false;
        s.book = {};
        s.orders = {};
    } else if (e.kind == 'T')
        match(t, i, e);
    else {
        if (e.kind == 'S') {
            s.book = {};
            s.synced = true;
            ++s.stats.books;
        } else if (!s.synced)
            return;
        else
            ++s.stats.changes;
        for (auto [p, q] : e.levels) {
            auto price = std::abs(p);
            auto &levels = p > 0 ? s.book.bids : s.book.asks;
            if (e.kind == 'D')
                q += levels[price];
            if (q < 0)
                throw std::runtime_error("negative depth");
            s.book.set(p > 0, price, q);
        }
        s.updated = t;
        if (!s.book.valid())
            s.orders = {};
        if (s.book.valid()) {
            if (s.previous && std::abs(s.mid() - s.anchor) >= cfg.shock)
                s.paused = t + 30 * sec;
            if (t - s.previous >= sec || !s.previous) {
                s.previous = t;
                s.anchor = s.mid();
            }
        }
    }
    exposure += s.risk() - before;
    mark(s);
    if (!halted && equity <= -cfg.loss)
        kill();
    if (!halted && (s.selected || s.risk()))
        quote(t, i);
}
void Pilot::report(Time t, std::ostream &out) const {
    out << "id\tseconds\tbooks\tchanges\tgaps\ttrades\tvolume\tsamples\teligible\tspread\tdepth\tqu"
           "otes\tfills\tfilled\tposition\tcash\tfees\tpnl\toutcome\theld_mark";
    for (auto type : {"proxy", "fill"})
        for (int h : {1, 10, 60})
            for (auto metric : {"n", "move", "net"})
                out << '\t' << type << h << '_' << metric;
    out << '\n' << std::setprecision(12);
    for (auto &s : states) {
        const auto &a = s.stats;
        out << s.spec.id << '\t' << (t - start) / sec << '\t' << a.books << '\t' << a.changes
            << '\t' << a.gaps << '\t' << a.trades << '\t' << a.volume << '\t' << a.samples << '\t'
            << a.eligible << '\t' << median(s.spreads, a.eligible) / scale << '\t'
            << (a.eligible ? std::exp2(median(s.depths, a.eligible) / 16.) : 0) << '\t' << a.quotes
            << '\t' << a.fills << '\t' << a.filled << '\t' << a.position << '\t' << a.cash << '\t'
            << a.fees << '\t' << a.pnl << '\t' << a.outcome << '\t'
            << int(a.position && (!s.synced || !s.book.valid() || t - s.updated > 30 * sec));
        for (auto series : {a.proxy, a.mark})
            for (auto m : series)
                out << '\t' << m.n << '\t' << m.move << '\t' << m.net;
        out << '\n';
    }
}
} // namespace pm
