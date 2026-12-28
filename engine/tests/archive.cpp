#include "archive.hpp"
#include "check.hpp"
using namespace pm;
int main() {
    std::filesystem::path dir = "testdata";
    std::filesystem::create_directory(dir);
    {
        Archive out(dir);
        out.append(1, 4, {'S', {{123, 678}, {-134, 555}}});
        out.append(2, 2, {'D', {{123, -67}}});
        out.append(3, 1, {'T', {{-555, 67}}, 2});
        out.append(4, 3, {'G'});
        out.append(5, 4, {'N', {}, 3});
        out.finish(6);
    }
    int count = 0;
    auto end = play(dir, [&](Time t, size_t i, const Event &e) {
        ++count;
        if (t == 5)
            CHECK(e.kind == 'N' && e.exchange == 3);
        if (t == 1)
            CHECK(i == 4 && e.levels[1].first == -134);
        if (t == 2)
            CHECK(i == 2 && e.levels[0].second == -67);
        if (t == 3)
            CHECK(e.kind == 'T' && e.exchange == 2);
        if (t == 4)
            CHECK(e.kind == 'G');
    });
    CHECK(count == 5 && end == 6);
    std::filesystem::remove(dir / "events.tsv.gz");
    std::filesystem::remove(dir);
}
