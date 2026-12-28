#include "sign.hpp"
#include "socket.hpp"
#include <curl/curl.h>
#include <fstream>
#include <iostream>
#include <set>
#include <thread>
using namespace pm;
// This optional connectivity check is excluded from the deterministic test suite.
int main(int argc, char **argv) try {
    if (argc != 5)
        return 1;
    curl_global_init(CURL_GLOBAL_DEFAULT);
    bool k = std::string(argv[1]) == "K";
    std::ifstream file(argv[2]);
    std::string line;
    Index ids;
    while (std::getline(file, line) && int(ids.size()) < std::stoi(argv[3])) {
        auto key = Json::parse(line).at("id").get<std::string>();
        if (key[0] == argv[1][0])
            ids.emplace(key.substr(2), ids.size());
    }
    if (ids.empty())
        return 1;
    size_t events = 0, trades = 0;
    std::set<size_t> snapshots;
    std::jthread worker([&](std::stop_token token) {
        try {
            listen(token, k, ids, [&](size_t i, Event e) {
                ++events;
                if (e.kind == 'S')
                    snapshots.insert(i);
                if (e.kind == 'T')
                    ++trades;
            });
        } catch (const std::exception &e) {
            std::cerr << e.what() << '\n';
        }
    });
    std::this_thread::sleep_for(std::chrono::seconds(std::stoi(argv[4])));
    worker.request_stop();
    worker.join();
    std::cout << argv[1] << " subscribed=" << ids.size() << " distinct_books=" << snapshots.size()
              << " events=" << events << " trades=" << trades << '\n';
    curl_global_cleanup();
    return snapshots.empty();
} catch (const std::exception &e) {
    std::cerr << e.what() << '\n';
    return 1;
}
