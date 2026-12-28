#include "tape.hpp"
#include <memory>
namespace pm {
using namespace std::chrono;
Time utc() {
    return duration_cast<microseconds>(system_clock::now().time_since_epoch()).count();
}
Tape::Tape(const std::string &path) : file(gzopen(path.c_str(), "wbx3")) {
    if (!file)
        throw std::runtime_error("cannot create new tape " + path);
}
Tape::~Tape() {
    if (file)
        gzclose(file);
}
void Tape::line(const Json &data) {
    // Anchor receipt order to a monotonic clock so wall-clock corrections cannot reorder feeds.
    Time t = start + duration_cast<microseconds>(Clock::now() - origin).count();
    auto s = Json::array({1, t, data}).dump() + "\n";
    if (!file || s.size() > 16 * 1024 * 1024 || gzwrite(file, s.data(), s.size()) != int(s.size()))
        throw std::runtime_error("tape write failed");
}
void Tape::write(const Json &data) {
    std::lock_guard guard(lock);
    line(data);
}
void Tape::finish() {
    std::lock_guard guard(lock);
    line(nullptr);
    if (gzclose(std::exchange(file, nullptr)) != Z_OK)
        throw std::runtime_error("tape close failed");
}
Time read(const std::string &path, const Visitor &visit) {
    std::unique_ptr<gzFile_s, decltype(&gzclose)> file(gzopen(path.c_str(), "rb"), gzclose);
    if (!file || gzdirect(file.get()))
        throw std::runtime_error("expected gzip tape");
    std::string line;
    char buf[16384];
    Time previous = 0;
    bool end = false;
    while (gzgets(file.get(), buf, sizeof buf)) {
        line += buf;
        if (line.size() > 16 * 1024 * 1024)
            throw std::runtime_error("oversized event");
        if (!line.ends_with('\n'))
            continue;
        auto row = Json::parse(line);
        line.clear();
        if (end || row.size() != 3 || row.at(0) != 1 || !row.at(1).is_number_integer() ||
            row.at(1) < previous || row.at(1) <= 0 || row.at(1) > INT64_MAX / 2)
            throw std::runtime_error("invalid tape header or clock");
        previous = row.at(1);
        end = row.at(2).is_null();
        if (!end)
            visit(previous, row.at(2));
    }
    // Require the end marker as well as gzip integrity. A failed capture can still have a valid
    // CRC.
    int code = 0;
    gzerror(file.get(), &code);
    if (!end || !line.empty() || code != Z_OK)
        throw std::runtime_error("incomplete or corrupt tape");
    return previous;
}
} // namespace pm
