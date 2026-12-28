#include "reference.hpp"
#include <cmath>
#include <fstream>
#include <sstream>
namespace pm {
void ReferenceTape::refresh() {
    if (path.empty())
        return;
    auto bytes = std::filesystem::file_size(path);
    if (bytes < offset)
        throw std::runtime_error("reference file truncated");
    if (bytes == offset)
        return;
    std::ifstream file(path, std::ios::binary);
    if (!file.seekg(offset))
        throw std::runtime_error("reference file unavailable");
    for (std::string line; std::getline(file, line);) {
        // A live writer can be partway through a line. Retry it on the next refresh.
        if (file.eof())
            break;
        Observation r;
        std::string id, extra;
        std::istringstream row(line);
        if (!(row >> r.received >> r.expires >> id >> r.probability >> r.source >> r.inputs) ||
            row >> extra || r.received <= 0 || r.expires <= r.received ||
            !std::isfinite(r.probability) || r.probability < 0 || r.probability > 1 ||
            r.inputs <= 0)
            throw std::runtime_error("invalid reference row");
        auto &prices = history[id];
        if (!prices.empty() && r.received <= prices.back().received)
            throw std::runtime_error("unordered reference");
        prices.push_back(std::move(r));
        offset += line.size() + 1;
    }
}
const Observation *ReferenceTape::get(const std::string &id, Time now) const {
    auto it = history.find(id);
    if (it == history.end())
        return nullptr;
    const auto &rows = it->second;
    // Use local receipt time. An earlier publisher timestamp cannot make a later quote
    // available in the past, even if the replay loaded tomorrow's rows at startup.
    auto pos = std::upper_bound(rows.begin(), rows.end(), now,
                                [](Time t, const auto &r) { return t < r.received; });
    if (pos == rows.begin())
        return nullptr;
    --pos;
    return now < pos->expires ? &*pos : nullptr;
}
std::optional<double> ReferenceTape::at(const std::string &id, Time t) const {
    if (auto r = get(id, t))
        return r->probability;
    return {};
}
PriceSource ReferenceTape::provider() const {
    if (path.empty())
        return {};
    return [this](const std::string &id, Time t) { return at(id, t); };
}
} // namespace pm
