#include "archive.hpp"
#include <charconv>
namespace pm {
Archive::Archive(const fs::path &dir) : file(gzopen((dir / "events.tsv.gz").c_str(), "wbx4")) {
    if (!file)
        throw std::runtime_error("new archive required");
    gzbuffer(file, 256 * 1024);
}
Archive::~Archive() {
    if (file)
        gzclose(file);
}
void Archive::append(Time t, size_t i, const Event &e) {
    line.clear();
    auto number = [&](int64_t v) {
        char buf[32];
        auto end = std::to_chars(buf, buf + sizeof buf, v).ptr;
        line.append(buf, end);
        line += '\t';
    };
    number(t);
    number(i);
    line += e.kind;
    line += '\t';
    number(e.exchange);
    for (auto [p, q] : e.levels) {
        number(p);
        number(q);
    }
    line.back() = '\n';
    if (gzwrite(file, line.data(), line.size()) != int(line.size()))
        throw std::runtime_error("archive write failed");
}
void Archive::flush() {
    if (gzflush(file, Z_SYNC_FLUSH) != Z_OK)
        throw std::runtime_error("archive flush failed");
}
void Archive::finish(Time t) {
    append(t, 0, {'E'});
    if (gzclose(std::exchange(file, nullptr)) != Z_OK)
        throw std::runtime_error("archive close failed");
}
Time play(const fs::path &dir, const std::function<void(Time, size_t, const Event &)> &visit) {
    std::unique_ptr<gzFile_s, decltype(&gzclose)> f(gzopen((dir / "events.tsv.gz").c_str(), "rb"),
                                                    gzclose);
    if (!f)
        throw std::runtime_error("archive missing");
    bool done = false;
    Time previous = 0;
    Event event{};
    char buf[65536];
    std::string line;
    while (gzgets(f.get(), buf, sizeof buf)) {
        line += buf;
        if (line.size() > 16 * 1024 * 1024)
            throw std::runtime_error("oversized event");
        if (!line.ends_with('\n'))
            continue;
        std::string_view rest = line;
        auto number = [&]() {
            int64_t v;
            auto end = rest.data() + rest.size();
            auto [ptr, rc] = std::from_chars(rest.data(), end, v);
            if (rc != std::errc{} || ptr == end || (*ptr != '\t' && *ptr != '\n') || v == INT64_MIN)
                throw std::runtime_error("bad tape column");
            rest.remove_prefix(ptr - rest.data() + 1);
            return v;
        };
        auto t = number(), i = number();
        if (done || t < previous || t > INT64_MAX / 2 || i < 0 || rest.size() < 3 ||
            rest[1] != '\t')
            throw std::runtime_error("invalid event header");
        previous = t;
        event.kind = rest[0];
        rest.remove_prefix(2);
        event.exchange = number();
        event.levels.clear();
        while (!rest.empty()) {
            auto p = number(), q = number();
            if (!p || std::abs(p) >= scale || std::abs(q) > INT64_MAX / 2)
                throw std::runtime_error("invalid level");
            event.levels.emplace_back(p, q);
        }
        if (std::string_view("SDUTGEXYN").find(event.kind) == std::string_view::npos)
            throw std::runtime_error("unknown event");
        if (event.kind == 'E')
            done = true;
        else
            visit(t, i, event);
        line.clear();
    }
    int code;
    gzerror(f.get(), &code);
    if (code != Z_OK || !done || !line.empty())
        throw std::runtime_error("incomplete tape");
    return previous;
}
} // namespace pm
