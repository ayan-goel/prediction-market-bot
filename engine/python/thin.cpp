// Keep selected rows in receipt order without materializing the entire multi-gigabyte archive.
#include <charconv>
#include <chrono>
#include <cstring>
#include <fstream>
#include <iostream>
#include <memory>
#include <thread>
#include <vector>
#include <zlib.h>
using namespace std::chrono_literals;
int main(int argc, char **argv) try {
    if (argc != 5)
        throw std::invalid_argument("thin SOURCE.gz NEW.gz INDICES FOLLOW_UNTIL");
    std::ifstream file(argv[3]);
    std::vector<int> mapping;
    int number = 0;
    for (size_t i; file >> i;) {
        if (i > 10000000 || i < mapping.size())
            throw std::invalid_argument("expected sorted indices");
        mapping.resize(i + 1, -1);
        mapping[i] = number++;
    }
    if (number == 0)
        throw std::invalid_argument("no selected indices");
    auto until = std::stoll(argv[4]);
    using File = std::unique_ptr<gzFile_s, decltype(&gzclose)>;
    File in(gzopen(argv[1], "rb"), gzclose), out(gzopen(argv[2], "wbx1"), gzclose);
    if (!in || !out)
        throw std::runtime_error("cannot open archive");
    gzbuffer(in.get(), 262144);
    std::string line;
    int64_t rows = 0, kept = 0;
    char buf[65536];
    bool finished = false;
    for (;;) {
        if (!gzgets(in.get(), buf, sizeof buf)) {
            int code;
            gzerror(in.get(), &code);
            if (code == Z_OK && finished && line.empty())
                break;
            // A growing gzip member can end mid-block. Only accept the original clean
            // end record and checksum. Never manufacture a successful end after a timeout.
            if ((code != Z_OK && code != Z_BUF_ERROR) || std::time(nullptr) >= until)
                throw std::runtime_error("incomplete or damaged input");
            std::this_thread::sleep_for(10s);
            gzclearerr(in.get());
            continue;
        }
        line += buf;
        if (finished || line.size() > 16 * 1024 * 1024)
            throw std::runtime_error("invalid archive row");
        if (!line.ends_with('\n'))
            continue;
        auto first = line.find('\t'), last = line.find('\t', first + 1);
        if (first == line.npos || last == line.npos || last + 2 >= line.size())
            throw std::runtime_error("bad row");
        size_t i = 0;
        auto [ptr, ec] = std::from_chars(line.data() + first + 1, line.data() + last, i);
        if (ec != std::errc{} || ptr != line.data() + last)
            throw std::runtime_error("bad index");
        char kind = line[last + 1];
        finished = kind == 'E';
        if (finished || kind == 'X' || (i < mapping.size() && mapping[i] >= 0)) {
            if (!finished && kind != 'X')
                line.replace(first + 1, last - first - 1, std::to_string(mapping[i]));
            if (gzwrite(out.get(), line.data(), line.size()) != int(line.size()))
                throw std::runtime_error("write failed");
            ++kept;
        }
        ++rows;
        line.clear();
    }
    if (gzclose(out.release()) != Z_OK)
        throw std::runtime_error("close failed");
    std::cout << number << " selected markets, retained " << kept << " of " << rows << " rows\n";
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
