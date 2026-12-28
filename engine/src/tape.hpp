#pragma once
#include <chrono>
#include <functional>
#include <mutex>
#include <nlohmann/json.hpp>
#include <zlib.h>
namespace pm {
using Json = nlohmann::json;
using Time = int64_t;
using Clock = std::chrono::steady_clock;
Time utc();
class Tape {
    std::mutex lock;
    gzFile file;
    Time start = utc();
    Clock::time_point origin = Clock::now();
    void line(const Json &);

  public:
    explicit Tape(const std::string &);
    ~Tape();
    void write(const Json &);
    void finish();
};
using Visitor = std::function<void(Time, const Json &)>;
Time read(const std::string &, const Visitor &);
} // namespace pm
