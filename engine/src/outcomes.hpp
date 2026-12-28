#pragma once
#include "wire.hpp"
#include <filesystem>
#include <fstream>
#include <sstream>
namespace pm {
struct Payout {
    Time resolved;
    size_t index;
    char kind;
};
inline std::vector<Payout> outcomes(const std::filesystem::path &path, const Index &ids) {
    std::ifstream f(path);
    if (!f)
        throw std::runtime_error("missing verified outcomes");
    std::vector<Payout> result;
    for (std::string line; std::getline(f, line);) {
        if (f.eof())
            break;
        std::istringstream row(line);
        std::string key, source, extra;
        Time resolved;
        int value;
        // The receipt must refer to this exact manifest and a public venue. Never follow
        // a URL in the evidence file. Only the separate public verifier accesses the network.
        if (!(row >> key >> resolved >> value >> source) || row >> extra || !ids.contains(key) ||
            resolved <= 0 || (value != 0 && value != 1) ||
            !(key.starts_with("K:")
                  ? source ==
                        "https://external-api.kalshi.com/trade-api/v2/markets/" + key.substr(2)
                  : source.starts_with("https://clob.polymarket.com/markets/0x")))
            throw std::runtime_error("invalid outcome evidence");
        result.push_back({resolved, ids.at(key), value ? 'Y' : 'N'});
    }
    return result;
}
} // namespace pm
