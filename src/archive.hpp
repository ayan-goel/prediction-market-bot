#pragma once
#include "pilot.hpp"
#include <filesystem>
namespace pm {
namespace fs = std::filesystem;
class Archive {
    gzFile file;
    std::string line;

  public:
    explicit Archive(const fs::path &);
    Archive(const Archive &) = delete;
    ~Archive();
    void append(Time, size_t, const Event &);
    void flush();
    void finish(Time);
};
Time play(const fs::path &, const std::function<void(Time, size_t, const Event &)> &);
} // namespace pm
