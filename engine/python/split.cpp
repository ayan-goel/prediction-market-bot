#include "archive.hpp"
#include <fstream>
#include <iostream>
using namespace pm;
int main(int argc, char **argv) try {
    if (argc != 5)
        throw std::invalid_argument("split ORIGINAL TRAIN HOLDOUT CUT_US");
    fs::path root = argv[1];
    Time cut = std::stoll(argv[4]);
    for (auto path : {argv[2], argv[3]}) {
        if (!fs::create_directory(path))
            throw std::runtime_error("new output path required");
        fs::copy_file(root / "markets.jsonl", fs::path(path) / "markets.jsonl");
    }
    Archive early(argv[2]), late(argv[3]);
    bool started = false;
    std::map<size_t, std::map<Units, Units>> levels;
    auto end = play(root, [&](Time t, size_t i, const Event &e) {
        if (t < cut) {
            early.append(t, i, e);
            if (e.kind == 'G' || e.kind == 'N' || e.kind == 'Y') {
                levels.erase(i);
                return;
            }
            if (e.kind == 'S')
                levels[i].clear();
            if (e.kind == 'S' || e.kind == 'U' || e.kind == 'D') {
                auto &book = levels.at(i);
                for (auto [p, q] : e.levels) {
                    if (e.kind == 'D')
                        q += book[p];
                    if (q < 0)
                        throw std::runtime_error("negative depth");
                    if (q)
                        book[p] = q;
                    else
                        book.erase(p);
                }
            }
            return;
        }
        if (!started) {
            // A new account starts flat with only the visible book immediately before
            // the cutoff. No queues, positions, risk state or scores cross the split.
            early.finish(cut);
            for (auto &[id, book] : levels) {
                Event snap{'S'};
                snap.levels.assign(book.begin(), book.end());
                late.append(cut, id, snap);
            }
            started = true;
            levels.clear();
        }
        late.append(t, i, e);
    });
    if (!started)
        throw std::runtime_error("cutoff outside capture");
    late.finish(end);
    std::cout << "cut=" << cut << " end=" << end << '\n';
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
