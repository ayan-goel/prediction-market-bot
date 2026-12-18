#include "tape.hpp"
#include "check.hpp"
#include <filesystem>
using namespace pm;
int main() {
    std::string path = "sample.gz";
    Json row = {"book", "K", "ABC", {{"yes", {1, 2}}}};
    {
        Tape out(path);
        out.write(row);
        out.finish();
    }
    int count = 0;
    read(path, [&](Time t, const Json &j) {
        CHECK(t > 0 && j == row);
        ++count;
    });
    CHECK(count == 1);
    rejects([&] { Tape duplicate(path); });
    std::filesystem::resize_file(path, std::filesystem::file_size(path) - 3);
    rejects([&] { read(path, [](auto, auto &) {}); });
    std::filesystem::remove(path);
    {
        Tape partial(path);
        partial.write(row);
    }
    rejects([&] { read(path, [](auto, auto &) {}); });
    std::filesystem::remove(path);
}
