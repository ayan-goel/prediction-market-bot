#include "wire.hpp"
namespace pm {
Json subscribe(bool kalshi, const std::vector<std::string> &ids) {
    // INVARIANT: the only outbound application messages are public data subscriptions and PING.
    // There is no caller-controlled command, URL, or channel list.
    if (kalshi)
        return {{"id", 1},
                {"cmd", "subscribe"},
                {"params", {{"channels", {"orderbook_delta", "trade"}}, {"market_tickers", ids}}}};
    return {{"type", "market"}, {"assets_ids", ids}, {"initial_dump", true}};
}
static Units px(const Json &v, bool bid, bool complement = false) {
    auto p = fixed(v);
    if (p <= 0 || p >= scale)
        throw std::runtime_error("price outside binary range");
    if (complement)
        p = scale - p;
    return bid ? p : -p;
}
static bool side(const std::string &s) {
    if (s == "BUY" || s == "bid" || s == "yes")
        return true;
    if (s == "SELL" || s == "ask" || s == "no")
        return false;
    throw std::runtime_error("unknown side");
}
static Time micros(int64_t ms) {
    if (ms <= 0 || ms > INT64_MAX / 1000)
        throw std::runtime_error("invalid market clock");
    return ms * 1000;
}
void Decoder::k(const Json &j, const Emit &emit) {
    auto kind = j.at("type");
    if (kind == "error")
        throw std::runtime_error("subscription error " +
                                 std::to_string(j.at("msg").value("code", 0)));
    if (kind != "orderbook_snapshot" && kind != "orderbook_delta" && kind != "trade")
        return;
    auto &m = j.at("msg");
    // A Kalshi sequence spans every ticker in one subscription. Any jump forces a fresh
    // connection and replacement snapshots for the entire shard, including quiet markets.
    if (j.contains("seq")) {
        auto n = j.at("seq").get<int64_t>();
        auto [it, first] = seqs.try_emplace(j.at("sid").get<int>(), n);
        if (!first && (n <= 0 || it->second != n - 1))
            throw std::runtime_error("Kalshi sequence gap");
        it->second = n;
    }
    auto i = ids.at(m.at("market_ticker").get<std::string>());
    if (kind == "trade") {
        if (!m.value("is_block_trade", false))
            emit(i, {'T',
                     {{px(m.at("yes_price_dollars"), side(m.at("taker_book_side"))),
                       fixed(m.at("count_fp"))}},
                     micros(m.at("ts_ms"))});
    } else if (kind == "orderbook_snapshot") {
        Event e{'S'};
        for (auto name : {"yes_dollars_fp", "no_dollars_fp"}) {
            if (!m.contains(name))
                continue;
            bool yes = name[0] == 'y';
            for (auto &v : m.at(name))
                e.levels.emplace_back(px(v.at(0), yes, !yes), fixed(v.at(1)));
        }
        emit(i, std::move(e));
    } else {
        auto q = m.at("delta_fp").get<std::string>();
        bool yes = side(m.at("side"));
        emit(i, {'D',
                 {{px(m.at("price_dollars"), yes, !yes),
                   q.starts_with("-") ? -fixed(q.substr(1)) : fixed(q)}}});
    }
}
void Decoder::p(const Json &j, const Emit &emit) {
    auto kind = j.at("event_type");
    if (kind == "price_change") {
        std::map<size_t, Event> batch;
        for (auto &v : j.at("price_changes")) {
            auto it = ids.find(v.at("asset_id").get<std::string>());
            if (it == ids.end())
                continue;
            auto i = it->second;
            if (!cursors.contains(i))
                continue;
            auto &[epoch, last] = cursors.at(i);
            auto seq = v.value("seq", int64_t{-1});
            auto publisher = v.value("epoch", "");
            if (seq >= 0 && epoch == publisher && seq <= last)
                continue;
            if (last >= 0 && (epoch != publisher || seq < 1 || seq - 1 != last))
                throw std::runtime_error("Polymarket sequence gap");
            epoch = publisher;
            last = seq;
            // A frame may replace both sides. Publish the batch atomically to avoid phantom
            // crosses.
            batch.try_emplace(i, Event{'U'})
                .first->second.levels.emplace_back(px(v.at("price"), side(v.at("side"))),
                                                   fixed(v.at("size")));
        }
        for (auto &[i, e] : batch)
            emit(i, std::move(e));
        return;
    }
    if (kind != "book" && kind != "last_trade_price")
        return;
    auto it = ids.find(j.at("asset_id").get<std::string>());
    if (it == ids.end())
        return;
    auto i = it->second;
    if (kind == "book") {
        auto seq = j.value("seq", int64_t{-1});
        auto epoch = j.value("epoch", "");
        if (cursors.contains(i) && cursors[i].first == epoch && seq >= 0 && seq < cursors[i].second)
            return;
        cursors[i] = {epoch, seq};
        Event e{'S'};
        for (auto name : {"bids", "asks"})
            for (auto &v : j.at(name))
                e.levels.emplace_back(px(v.at("price"), name[0] == 'b'), fixed(v.at("size")));
        emit(i, std::move(e));
    } else
        emit(i, {'T',
                 {{px(j.at("price"), side(j.at("side"))), fixed(j.at("size"))}},
                 micros(std::stoll(j.at("timestamp").get<std::string>()))});
}
} // namespace pm
