#pragma once
#include "tape.hpp"
#include <filesystem>
#include <optional>
#include <unordered_map>
namespace pm {
using PriceSource = std::function<std::optional<double>(const std::string &, Time)>;
struct Observation {
    Time received, expires;
    double probability;
    std::string source;
    int inputs;
};
class ReferenceTape {
    std::filesystem::path path;
    uintmax_t offset = 0;
    std::unordered_map<std::string, std::vector<Observation>> history;

  public:
    explicit ReferenceTape(const std::string &file) : path(file) { refresh(); }
    void refresh();
    const Observation *get(const std::string &, Time) const;
    std::optional<double> at(const std::string &, Time) const;
    PriceSource provider() const;
    const auto &observations() const { return history; }
};
} // namespace pm
