#include "feeds.hpp"
#include <iomanip>
namespace pm {
std::vector<std::string> kalshi_ids(const Json &trades, size_t n) {
    std::map<std::string, int> counts;
    for (const auto &trade : trades) {
        auto id = trade.at("ticker").get<std::string>();
        if (!id.starts_with("KXMVE"))
            ++counts[id];
    }
    std::vector<std::string> ids;
    for (auto &[id, count] : counts)
        ids.push_back(id);
    // Recent print counts bias the sample toward active single contracts. Break ties by ticker.
    std::stable_sort(ids.begin(), ids.end(),
                     [&](auto &a, auto &b) { return counts.at(a) > counts.at(b); });
    if (ids.size() > n)
        ids.resize(n);
    return ids;
}
static Json array_field(const Json &v) {
    return v.is_string() ? Json::parse(v.get<std::string>()) : v;
}
Labels poly_ids(const Json &markets, size_t n) {
    Labels result;
    for (const auto &m : markets) {
        if (result.size() == n)
            break;
        if (!m.value("acceptingOrders", false) || !m.contains("bestBid") ||
            !m.contains("bestAsk") || !m.at("bestBid").is_number() ||
            !m.at("bestAsk").is_number() || m.at("bestBid") <= 0 || m.at("bestAsk") >= 1 ||
            m.at("bestAsk") <= m.at("bestBid"))
            continue;
        auto tokens = array_field(m.at("clobTokenIds")), outcomes = array_field(m.at("outcomes"));
        // One outcome per binary market avoids ranking mirrored liquidity twice.
        if (tokens.size() == 2 && outcomes.size() == 2)
            result.emplace(tokens.at(0).get<std::string>(), m.at("slug").get<std::string>() +
                                                                " / " +
                                                                outcomes.at(0).get<std::string>());
    }
    return result;
}
Time trade_time(const std::string &stamp) {
    std::tm tm{};
    std::istringstream in(stamp);
    in >> std::get_time(&tm, "%Y-%m-%dT%H:%M:%S");
    if (!in || !stamp.ends_with('Z'))
        throw std::invalid_argument("expected UTC trade timestamp");
    std::string fraction;
    if (stamp.size() > 20) {
        fraction = stamp.substr(20, stamp.size() - 21);
        if (stamp.at(19) != '.' || fraction.find_first_not_of("0123456789") != std::string::npos)
            throw std::invalid_argument("bad trade timestamp");
    }
    fraction.resize(6, '0');
    return timegm(&tm) * 1000000LL + std::stoi(fraction);
}
bool TradeWindow::accept(const Json &trade) {
    auto t = trade_time(trade.at("created_time"));
    return t >= floor && !trade.value("is_block_trade", false) &&
           ids.emplace(trade.at("trade_id").get<std::string>(), t).second;
}
void TradeWindow::advance(Time request_time) {
    // Overlap successful polls by ten seconds to tolerate delayed publication and whole-second
    // filters.
    floor = std::max(floor, request_time - 10000000);
    std::erase_if(ids, [&](auto &p) { return p.second < floor; });
}
} // namespace pm
