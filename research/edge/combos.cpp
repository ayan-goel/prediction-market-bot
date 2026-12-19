// Replay mapped payoff bounds with independent five-unit taker limits. P&L assumes
// matched legs settle at the mapped floor. Separate venues cannot guarantee atomic fills.
#include "replay.hpp"
#include <algorithm>
#include <array>
#include <charconv>
#include <cmath>
#include <cstring>
#include <deque>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <memory>
#include <queue>
#include <set>
#include <sstream>

namespace {
namespace fs = std::filesystem;
using namespace pm;
using namespace std;
constexpr Time second = 1000000, latency = 250000;
constexpr Units clip = 5;
constexpr Time never = INT64_MAX;

void check(bool ok, const char *message) {
    if (!ok)
        throw runtime_error(message);
}

double dollars(Units v) {
    return double(v) / scale;
}

struct Leg {
    size_t index;
    bool yes;
    auto operator<=>(const Leg &) const = default;
};

struct Market {
    Book book;
    vector<size_t> watchers;
    Time expiry = 0, updated = 0;
    double minimum = 0, rate = -1;
    bool kalshi = false, synced = false, fresh = false, scheduled = false, terminal = false;

    auto touch() const {
        return array<Units, 4>{book.bid(), book.ask(),
                               book.bids.empty() ? 0 : book.bids.rbegin()->second,
                               book.asks.empty() ? 0 : book.asks.begin()->second};
    }

    bool quoted(bool diagnostic) const {
        return fresh && !book.bids.empty() && !book.asks.empty() &&
               (diagnostic || book.bid() < book.ask());
    }

    Units price(bool yes) const { return yes ? book.ask() : scale - book.bid(); }
    Units depth(bool yes) const {
        return yes ? book.asks.begin()->second : book.bids.rbegin()->second;
    }

    Units fee(Units price) const {
        // All cash is in microdollars. Remove only floating-point noise at exact
        // rounding boundaries. A buy of NO has its own positive collateral outlay.
        long double model = (long double)rate * clip * price * (scale - price) / scale;
        if (!kalshi)
            return 10 * llround(model / 10 + 1e-10L);
        Units cost = price * clip + Units(ceil(model - 1e-9L));
        return (cost + 99) / 100 * 100 - price * clip;
    }
};

struct Distribution {
    int64_t episodes = 0, censored = 0;
    Time duration = 0, longest = 0;
    Units max_margin = 0, max_depth = 0;
};

struct Survival {
    int64_t survived = 0, partial = 0, censored = 0;
};

enum Series { Gross, Net, Gross5, Net5, Count };

struct Summary {
    int64_t tested = 0, observed = 0, unknown_fees = 0, above_min = 0, diagnostics = 0;
    int64_t conflicts = 0, fills = 0;
    Time observed_us = 0;
    array<Distribution, Count> series{};
    Survival base, stress;
};

struct Quote {
    Units gross = 0, fees = 0, depth = 0;
    Units net() const { return gross - fees; }
};

struct Setup {
    string strategy, id, cluster;
    Summary *summary = nullptr;
    vector<Leg> legs;
    Time cutoff = 0, release = 0, last = 0;
    Units payoff = 0;
    bool fees_known = true, size_ok = true, diagnostic = false, seen = false, dirty = false;
    Quote current;
    array<Time, Count> since{never, never, never, never};
};

struct Attempt {
    size_t index;
    Time signal;
    vector<Units> limits;
    size_t trade = SIZE_MAX;
};

struct Trade {
    size_t index;
    Time entry;
    Quote quote;
    Units max_unmatched;
    int stress = -1;
};

int64_t number(string_view &s, char separator) {
    int64_t value = 0;
    auto end = s.data() + s.size();
    auto [ptr, ec] = from_chars(s.data(), end, value);
    check(ec == errc{} && ptr < end && *ptr == separator, "invalid integer field");
    s.remove_prefix(ptr - s.data() + 1);
    return value;
}

vector<Leg> parse_legs(string field, size_t markets) {
    field += ',';
    string_view rest(field);
    vector<Leg> legs;
    while (!rest.empty()) {
        char sign = rest.front();
        check(sign == '+' || sign == '-', "expected signed market index");
        rest.remove_prefix(1);
        check(rest.front() >= '0' && rest.front() <= '9', "expected unsigned index after sign");
        auto i = number(rest, ',');
        check(i >= 0 && size_t(i) < markets, "invalid market index");
        legs.push_back({size_t(i), sign == '+'});
    }
    check(legs.size() >= 2, "expected multiple legs");
    sort(legs.begin(), legs.end());
    for (size_t n = 1; n < legs.size(); ++n)
        check(legs[n - 1].index != legs[n].index ||
                  (legs.size() == 2 && legs[n - 1].yes != legs[n].yes),
              "repeated instrument in basket");
    return legs;
}

struct Scanner {
    vector<Market> markets;
    vector<Setup> setups;
    map<string, Summary> summaries;
    vector<Trade> trades;
    set<pair<string, size_t>> committed;
    vector<size_t> dirty;
    deque<Attempt> base, stress;

    // Keep one freshness timer per active book, independent of message frequency.
    using Deadline = tuple<Time, bool, size_t>;
    priority_queue<Deadline, vector<Deadline>, greater<Deadline>> deadlines;
    Time now = -1;
    bool stopped = false;

    void load(const fs::path &root, const fs::path &mapping) {
        ifstream manifest(root / "markets.jsonl"), input(mapping);
        check(manifest && input, "missing manifest or mapping");
        string line;
        while (getline(manifest, line)) {
            auto spec = Json::parse(line);
            auto id = spec.at("id").get<string>();
            check(id.starts_with("K:") || id.starts_with("P:"), "unknown venue");
            auto &m = markets.emplace_back();
            m.kalshi = id.starts_with("K:");
            auto seconds = spec.at("expiry").get<Time>();
            check(seconds >= 0 && seconds <= never / second, "invalid market expiry");
            m.expiry = seconds * second;
            m.minimum = spec.at("minimum").get<double>();
            if (spec.contains("taker") && spec.at("taker").is_number())
                m.rate = spec.at("taker").get<double>();
        }
        check(manifest.eof(), "manifest read error");

        set<pair<string, string>> ids;
        set<pair<string, vector<Leg>>> unique;
        while (getline(input, line)) {
            if (line.empty())
                continue;
            istringstream row(line);
            Setup s;
            string legs, extra;
            double payoff;
            check((row >> s.strategy >> s.id >> s.cluster >> payoff >> s.cutoff >> legs) &&
                      !(row >> extra) &&
                      s.strategy.find_first_not_of("abcdefghijklmnopqrstuvwxyz0123456789_") ==
                          string::npos,
                  "invalid mapping row");
            s.legs = parse_legs(legs, markets.size());
            if (!unique.emplace(s.strategy, s.legs).second)
                continue;
            check(ids.emplace(s.strategy, s.id).second, "duplicate setup id");
            check(payoff > 0 && payoff <= s.legs.size() && s.cutoff >= 0,
                  "invalid payoff or cutoff");
            s.payoff = llround(payoff * scale) * clip;
            check(abs(payoff * scale - double(s.payoff / clip)) < 1e-6, "sub-microdollar payoff");
            s.diagnostic = s.legs.front().index == s.legs.back().index;
            check(!s.diagnostic || s.payoff == clip * scale, "invalid diagnostic payoff");
            s.release = s.cutoff;
            for (auto [index, yes] : s.legs) {
                auto &m = markets[index];
                // No new risk after the first close. Keep the outlay locked until
                // the last estimated expiry even if one contract resolves earlier.
                // Gamma's sports endDate can be tipoff. Only the reviewed cross-sport
                // mapper supplies a later early-play cutoff, never more than one hour.
                auto end = !m.kalshi && s.strategy.starts_with("cross_") && m.expiry>0
                           ? m.expiry+3600*second : m.expiry;
                s.cutoff = min(s.cutoff, end);
                s.release = max(s.release, m.expiry);
                s.fees_known &= m.rate >= 0 && m.rate <= 1;
                s.size_ok &= m.minimum > 0 && m.minimum <= clip;
                if (m.watchers.empty() || m.watchers.back() != setups.size())
                    m.watchers.push_back(setups.size());
            }
            auto &sum = summaries[s.strategy];
            s.summary = &sum;
            ++sum.tested;
            sum.unknown_fees += !s.fees_known;
            sum.above_min += !s.size_ok;
            sum.diagnostics += s.diagnostic;
            deadlines.emplace(s.cutoff, false, setups.size());
            setups.push_back(move(s));
        }
        check(input.eof(), "mapping read error");
        // Each basket still stops at its own cutoff. A book can serve multiple baskets.
        for(auto& market:markets)
            for(auto i:market.watchers)
                market.expiry=max(market.expiry,setups[i].cutoff);
    }

    Quote evaluate(const Setup &s) const {
        Quote q{s.payoff, 0, INT64_MAX};
        for (auto [i, yes] : s.legs) {
            const auto &m = markets[i];
            if (!m.quoted(s.diagnostic))
                return {};
            q.gross -= clip * m.price(yes);
            q.depth = min(q.depth, m.depth(yes));
        }
        // Fees are nonnegative, so a nonpositive gross bound cannot pass a net test.
        if (q.gross > 0 && s.fees_known)
            for (auto [i, yes] : s.legs)
                q.fees += markets[i].fee(markets[i].price(yes));
        return q;
    }

    void transition(size_t i, Quote next, bool censor = false) {
        auto &s = setups[i];
        auto &sum = *s.summary;
        if (s.current.depth)
            sum.observed_us += now - s.last;
        if (next.depth && !s.seen) {
            s.seen = true;
            ++sum.observed;
        }
        bool sized = next.depth >= clip * scale && s.size_ok;
        Units net = s.fees_known ? next.net() : 0;
        array<Units, Count> margin{next.gross, net, sized ? next.gross : 0, sized ? net : 0};
        for (size_t k = 0; k < Count; ++k) {
            auto &from = s.since[k];
            auto &stats = sum.series[k];
            if (margin[k] <= 0) {
                if (from != never) {
                    stats.duration += now - from;
                    stats.longest = max(stats.longest, now - from);
                    stats.censored += censor;
                    from = never;
                }
                continue;
            }
            stats.max_margin = max(stats.max_margin, margin[k]);
            stats.max_depth = max(stats.max_depth, next.depth);
            if (from == never) {
                from = now;
                ++stats.episodes;
                if (k == Net5) {
                    Attempt a{i, now, {}};
                    for (auto [index, yes] : s.legs)
                        a.limits.push_back(markets[index].price(yes));
                    base.push_back(move(a));
                }
            }
        }
        s.last = now;
        s.current = next;
    }

    void arrive(Attempt &a, bool slow) {
        auto &s = setups[a.index];
        auto &sum = *s.summary;
        auto &result = slow ? sum.stress : sum.base;
        // A still-profitable basket can have one unfillable leg. Compare each
        // touch to its original limit and disclose one-sided execution risk.
        size_t matches = 0;
        Units cheapest = INT64_MAX;
        if (now < s.cutoff && !stopped) {
            for (size_t n = 0; n < s.legs.size(); ++n) {
                auto [i, yes] = s.legs[n];
                const auto &m = markets[i];
                if (m.quoted(s.diagnostic) && m.depth(yes) >= clip * scale &&
                    m.price(yes) <= a.limits[n]) {
                    ++matches;
                    cheapest = min(cheapest, clip * m.price(yes) + m.fee(m.price(yes)));
                }
            }
        }
        result.partial += matches && matches < s.legs.size();
        // The opening timestamp identifies one uninterrupted net/depth episode.
        // A stale timer must never execute against a later recovery.
        bool survived = s.since[Net5] == a.signal && matches == s.legs.size();
        result.survived += survived;
        if (slow) {
            if (a.trade != SIZE_MAX)
                trades[a.trade].stress = survived;
            return;
        }
        if (!survived || s.diagnostic)
            return;
        for (auto leg : s.legs)
            if (committed.contains({s.strategy, leg.index})) {
                ++sum.conflicts;
                return;
            }
        for (auto leg : s.legs)
            committed.emplace(s.strategy, leg.index);
        ++sum.fills;
        a.trade = trades.size();
        trades.push_back({a.index, now, s.current, s.payoff - s.current.net() - cheapest});
    }

    void changed(const Market &m) {
        for (auto i : m.watchers)
            if (!setups[i].dirty && now < setups[i].cutoff) {
                setups[i].dirty = true;
                dirty.push_back(i);
            }
    }

    static Time stale(const Market &m) {
        // Receipt times are integral. At exactly 30 seconds the book is still eligible.
        return m.updated + 30 * second + 1;
    }

    void flush() {
        while (!deadlines.empty() && get<0>(deadlines.top()) <= now) {
            auto [at, book, i] = deadlines.top();
            deadlines.pop();
            if (!book) {
                transition(i, {});
                continue;
            }
            auto &m = markets[i];
            if (m.fresh && stale(m) > now) {
                deadlines.emplace(stale(m), true, i);
                continue;
            }
            m.scheduled = false;
            if (m.fresh) {
                m.fresh = false;
                changed(m);
            }
        }
        // Batch simultaneous receipts so transient ordering within a frame cannot
        // create a signal. Break ties for shared legs by original mapping order.
        sort(dirty.begin(), dirty.end());
        for (auto i : dirty) {
            auto &s = setups[i];
            s.dirty = false;
            if (now < s.cutoff)
                transition(i, evaluate(s));
        }
        dirty.clear();

        while (!base.empty() && base.front().signal + latency <= now) {
            arrive(base.front(), false);
            stress.push_back(move(base.front()));
            base.pop_front();
        }
        while (!stress.empty() && stress.front().signal + second <= now) {
            arrive(stress.front(), true);
            stress.pop_front();
        }
    }

    void advance(Time t) {
        if (t == now)
            return;
        for (;;) {
            flush();
            Time due = t;
            if (!deadlines.empty())
                due = min(due, get<0>(deadlines.top()));
            if (!base.empty())
                due = min(due, base.front().signal + latency);
            if (!stress.empty())
                due = min(due, stress.front().signal + second);
            now = due;
            // Ties with a book change execute only after that receipt has been applied.
            if (now == t)
                return;
        }
    }

    void event(Time t, size_t i, char kind, string_view row) {
        if (stopped || kind == 'T')
            return;
        if (kind == 'X') {
            advance(t);
            stopped = true;
            for (size_t j = 0; j < setups.size(); ++j)
                transition(j, {});
            dirty.clear();
            return;
        }
        auto &m = markets.at(i);
        if (m.watchers.empty() || m.terminal || t >= m.expiry)
            return;
        advance(t);
        if (kind == 'G' || kind == 'Y' || kind == 'N') {
            // A snapshot at this same timestamp cannot bridge an explicit gap.
            m.book = {};
            m.fresh = m.synced = false;
            m.terminal = kind != 'G';
            for (auto j : m.watchers)
                if (setups[j].current.depth)
                    transition(j, {});
            return;
        }
        auto before = m.touch();
        if (kind == 'S') {
            m.book = {};
            m.synced = true;
        } else if (!m.synced)
            return;
        number(row, '\t');
        while (!row.empty()) {
            auto p = number(row, '\t'), q = number(row, '\t');
            check(p && p > -scale && p < scale, "invalid price");
            auto &levels = p > 0 ? m.book.bids : m.book.asks;
            auto px = abs(p);
            if (kind == 'D') {
                Units prior = levels[px];
                check(q >= -prior && q <= INT64_MAX - prior, "inconsistent depth");
                q += prior;
            }
            check(q >= 0, "negative size");
            if (q)
                levels[px] = q;
            else
                levels.erase(px);
        }
        m.updated = t;
        if (!m.scheduled) {
            deadlines.emplace(stale(m), true, i);
            m.scheduled = true;
        }
        if (!m.fresh || before != m.touch())
            changed(m);
        m.fresh = true;
    }

    void finish(Time t) {
        if (!stopped) {
            advance(t);
            flush();
        }
        // E gives no evidence beyond receipt time. A broken episode has already
        // failed, but a live one with a pending arrival is right-censored.
        for (auto &a : base)
            if (auto &s = setups[a.index]; s.since[Net5] == a.signal) {
                ++s.summary->base.censored;
                ++s.summary->stress.censored;
            }
        for (auto &a : stress) {
            auto &s = setups[a.index];
            if (s.since[Net5] == a.signal)
                ++s.summary->stress.censored;
            else if (a.trade != SIZE_MAX)
                trades[a.trade].stress = 0;
        }
        for (size_t i = 0; i < setups.size(); ++i)
            transition(i, {}, true);
    }

    void replay(const fs::path &root) {
        unique_ptr<gzFile_s, decltype(&gzclose)> f(gzopen((root / "events.tsv.gz").c_str(), "rb"),
                                                   gzclose);
        check(bool(f), "cannot open tape");
        gzbuffer(f.get(), 256 * 1024);
        Time previous = 0;
        bool done = false;
        string partial;
        char buf[65536];
        while (gzgets(f.get(), buf, sizeof buf)) {
            // Most rows fit in the read buffer. Only large snapshots need a copy.
            auto length = strlen(buf);
            check(!done && length && partial.size() + length <= 16 * 1024 * 1024,
                  "trailing or oversized tape row");
            if (buf[length - 1] != '\n') {
                partial.append(buf, length);
                continue;
            }
            buf[length - 1] = '\t';
            string_view row(buf, length);
            if (!partial.empty()) {
                partial.append(row);
                row = partial;
            }
            auto t = number(row, '\t'), i = number(row, '\t');
            check(t >= previous && t < never / 2 && i >= 0 && row.size() >= 4 && row[1] == '\t',
                  "invalid tape header");
            previous = t;
            char kind = row[0];
            check(string_view("SDUTGEXYN").find(kind) != string_view::npos, "invalid event type");
            row.remove_prefix(2);
            // Unmapped snapshots can contain thousands of levels. Decode only
            // their headers, retaining global stop and clean-end semantics.
            if (kind == 'E')
                done = true;
            else
                event(t, i, kind, row);
            partial.clear();
        }
        int code;
        gzerror(f.get(), &code);
        check(done && code == Z_OK && partial.empty(), "incomplete tape");
        finish(previous);
    }

    void write(const fs::path &out) const {
        check(fs::create_directory(out), "new output directory required");
        ofstream ledger(out / "trades.tsv"), report(out / "summary.tsv");
        ledger << setprecision(15)
               << "strategy\tcluster\tid\tentry_us\texit_us\tpnl\tfees\tcapital"
                  "\tunits\tstress1s\tmin_depth\tgross\tmax_unmatched_cost\tlegs\n";
        for (auto &trade : trades) {
            const auto &s = setups[trade.index];
            auto q = trade.quote;
            ledger << s.strategy << '\t' << s.cluster << '\t' << s.id << '\t' << trade.entry << '\t'
                   << s.release << '\t' << dollars(q.net()) << '\t' << dollars(q.fees) << '\t'
                   << dollars(s.payoff - q.net()) << '\t' << clip << '\t';
            if (trade.stress >= 0)
                ledger << trade.stress;
            ledger << '\t' << dollars(q.depth) << '\t' << dollars(q.gross) << '\t'
                   << dollars(trade.max_unmatched) << '\t';
            for (size_t n = 0; n < s.legs.size(); ++n)
                ledger << (n ? "," : "") << (s.legs[n].yes ? '+' : '-') << s.legs[n].index;
            ledger << '\n';
        }
        report << setprecision(15)
               << "strategy\ttested\tobserved\tobserved_us\tunknown_fees"
                  "\tminimum_ineligible\tdiagnostics";
        for (string_view name : {"gross", "net", "gross5", "net5"})
            for (auto field : {"episodes", "us", "max_us", "max_margin", "max_depth", "censored"})
                report << '\t' << name << '_' << field;
        report << "\tsurvive250\tpartial250\tcensored250\tsurvive1s\tpartial1s\tcensored1s"
                  "\tconflicts\tfills\n";
        for (auto &[strategy, sum] : summaries) {
            report << strategy << '\t' << sum.tested << '\t' << sum.observed << '\t'
                   << sum.observed_us << '\t' << sum.unknown_fees << '\t' << sum.above_min << '\t'
                   << sum.diagnostics;
            // Duration is summed setup-time. Margins are dollars per basket unit,
            // independently maximized from the weakest leg's displayed quantity.
            for (auto &d : sum.series)
                report << '\t' << d.episodes << '\t' << d.duration << '\t' << d.longest << '\t'
                       << dollars(d.max_margin) / clip << '\t' << dollars(d.max_depth) << '\t'
                       << d.censored;
            for (auto &r : {sum.base, sum.stress})
                report << '\t' << r.survived << '\t' << r.partial << '\t' << r.censored;
            report << '\t' << sum.conflicts << '\t' << sum.fills << '\n';
        }
        report.close();
        ledger.close();
        check(report && ledger, "output write failed");
    }
};
} // namespace

int main(int argc, char **argv) try {
    check(argc == 4, "usage: combos ROOT MAPPING.tsv NEW_OUTPUT_DIR");
    check(!fs::exists(argv[3]), "new output directory required");
    Scanner scanner;
    scanner.load(argv[1], argv[2]);
    scanner.replay(argv[1]);
    scanner.write(argv[3]);
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
