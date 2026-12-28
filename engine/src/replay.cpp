#include "replay.hpp"
#include <set>
namespace pm {
Units fixed(const std::string &s) {
    // Decimal strings must map to identical price keys across snapshots and absolute updates.
    auto point = s.find('.');
    auto whole = s.substr(0, point);
    auto frac = point == std::string::npos ? "" : s.substr(point + 1);
    if (whole.empty() || frac.size() > 6 ||
        (whole + frac).find_first_not_of("0123456789") != std::string::npos)
        throw std::invalid_argument("invalid decimal: " + s);
    frac.resize(6, '0');
    return std::stoll(whole + frac);
}
static Units price(const Json &v) {
    auto value = fixed(v);
    if (value > scale)
        throw std::invalid_argument("price exceeds payout");
    return value;
}
static Time exchange_us(const std::string &ms) {
    // Bound the wire timestamp before converting to microseconds. A wrapped time could
    // incorrectly qualify an old trade for a simulated fill.
    if (ms.empty() || ms.size() > 15 || ms.find_first_not_of("0123456789") != std::string::npos)
        throw std::invalid_argument("invalid millisecond timestamp");
    return std::stoll(ms) * 1000;
}
static bool buy(const std::string &side) {
    if (side == "BUY" || side == "bid")
        return true;
    if (side == "SELL" || side == "ask")
        return false;
    throw std::invalid_argument("unknown taker or book side");
}
void Book::set(bool buy, Units px, Units size) {
    auto &levels = buy ? bids : asks;
    if (size)
        levels[px] = size;
    else
        levels.erase(px);
}
void Market::invalidate() {
    synced = false;
    book = {};
    ++gaps;
}
void Replay::trade(Time t, Market &m, Print p) {
    if (p.size <= 0 || m.volume > INT64_MAX - p.size)
        throw std::invalid_argument("invalid trade volume");
    ++m.trades;
    m.volume += p.size;
    notify(t, m, p);
}
void Replay::poly(Time t, const Json &e) {
    auto kind = e.at("event_type");
    if (kind == "price_change") {
        std::set<std::string> changed;
        for (auto &v : e.at("price_changes")) {
            auto key = "P:" + v.at("asset_id").get<std::string>();
            // Some frames include the complementary token even for a single-token subscription.
            if (!markets.contains(key))
                continue;
            auto &m = markets.at(key);
            if (!m.synced)
                continue;
            auto seq = v.value("seq", int64_t{-1});
            auto epoch = v.value("epoch", "");
            if (epoch == m.epoch && seq >= 0 && seq <= m.seq)
                continue;
            changed.insert(key);
            if (m.seq >= 0 && (epoch != m.epoch || seq != m.seq + 1)) {
                // Never infer skipped levels. Wait for a fresh snapshot before quoting again.
                m.invalidate();
                continue;
            }
            m.book.set(buy(v.at("side")), price(v.at("price")), fixed(v.at("size")));
            m.seq = seq;
            m.epoch = epoch;
            m.updated = t;
            ++m.changes;
        }
        for (auto &key : changed)
            notify(t, markets.at(key), {});
    } else if (kind == "book" || kind == "last_trade_price") {
        auto key = "P:" + e.at("asset_id").get<std::string>();
        if (!markets.contains(key))
            return;
        auto &m = markets.at(key);
        if (kind == "book") {
            auto seq = e.value("seq", int64_t{-1});
            auto epoch = e.value("epoch", "");
            if (m.synced && m.epoch == epoch && seq >= 0 && seq < m.seq)
                return;
            m.book = {};
            for (auto side : {"bids", "asks"})
                for (auto &v : e.at(side))
                    m.book.set(std::string_view(side) == "bids", price(v.at("price")),
                               fixed(v.at("size")));
            m.seq = seq;
            m.epoch = epoch;
            ++m.snapshots;
            m.synced = true;
            m.updated = t;
            notify(t, m, {});
        } else {
            trade(t, m,
                  {buy(e.at("side")), price(e.at("price")), fixed(e.at("size")),
                   exchange_us(e.at("timestamp"))});
        }
    }
}
void Replay::apply(Time t, const Json &row) {
    auto kind = row.at(0);
    const auto &e = row.at(1);
    if (kind == "markets") {
        if (!markets.empty())
            throw std::runtime_error("repeated market header");
        for (auto &id : e) {
            auto &m = markets["K:" + id.get<std::string>()];
            m.name = "K:" + id.get<std::string>();
            m.label = id;
        }
        for (auto &[id, label] : row.at(2).items()) {
            auto &m = markets["P:" + id];
            m.name = "P:" + id;
            m.label = label;
        }
    } else if (kind == "P")
        poly(t, e);
    else if (kind == "K") {
        auto &m = markets.at("K:" + e.get<std::string>());
        m.book = {};
        for (auto &v : row.at(2).at("yes_dollars"))
            m.book.set(true, price(v.at(0)), fixed(v.at(1)));
        // A resting NO bid p is a YES offer at 1-p, with the same contract count.
        for (auto &v : row.at(2).at("no_dollars"))
            m.book.set(false, scale - price(v.at(0)), fixed(v.at(1)));
        m.synced = true;
        m.updated = t;
        ++m.snapshots;
        notify(t, m, {});
    } else if (kind == "T") {
        auto &m = markets.at("K:" + e.at("ticker").get<std::string>());
        trade(t, m,
              {buy(e.at("taker_book_side")), price(e.at("yes_price_dollars")),
               fixed(e.at("count_fp")), trade_time(e.at("created_time"))});
    } else if (kind == "gap") {
        auto prefix = e.get<std::string>() + ":" + row.at(2).get<std::string>();
        for (auto &[key, m] : markets)
            if (key == prefix || (prefix == "P:" && key.starts_with(prefix))) {
                m.invalidate();
                notify(t, m, {});
            }
    } else
        throw std::invalid_argument("unknown event type");
}
} // namespace pm
