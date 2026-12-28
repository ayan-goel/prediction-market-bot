#include "deadline.hpp"
#include "feeds.hpp"
#include <curl/curl.h>
#include <future>
#include <iostream>
#include <poll.h>
#include <thread>
using namespace pm;
using namespace std::chrono_literals;
namespace {
const std::string kalshi = "https://external-api.kalshi.com/trade-api/v2/markets/";
const std::string gamma =
    "https://gamma-api.polymarket.com/"
    "markets?active=true&closed=false&order=volume24hr&ascending=false&limit=100";
const std::string stream = "wss://ws-subscriptions-clob.polymarket.com/ws/market";
using Deadline = Clock::time_point;
struct TransportError : std::runtime_error {
    using std::runtime_error::runtime_error;
};
void check(CURLcode code) {
    if (code != CURLE_OK)
        throw TransportError(curl_easy_strerror(code));
}

size_t collect(char *data, size_t width, size_t n, void *user) {
    auto &body = *static_cast<std::string *>(user);
    if (width * n + body.size() > 16 * 1024 * 1024)
        return 0;
    try {
        body.append(data, width * n);
    } catch (...) {
        return 0;
    }
    return width * n;
}
class Client {
    std::unique_ptr<CURL, decltype(&curl_easy_cleanup)> handle{curl_easy_init(), curl_easy_cleanup};
    CURL *c = handle.get();
    Deadline next{};
    std::chrono::milliseconds spacing = 300ms;

  public:
    Client() {
        if (!c)
            throw std::runtime_error("curl initialization failed");
        // Public endpoints only. Never load credentials or follow a redirect to another host.
        check(curl_easy_setopt(c, CURLOPT_PROTOCOLS_STR, "https,wss"));
        check(curl_easy_setopt(c, CURLOPT_TIMEOUT_MS, 8000L));
        check(curl_easy_setopt(c, CURLOPT_NOSIGNAL, 1L));
        check(curl_easy_setopt(c, CURLOPT_USERAGENT, "prediction-research/1"));
        check(curl_easy_setopt(c, CURLOPT_ACCEPT_ENCODING, ""));
    }
    Json get(const std::string &url) {
        std::this_thread::sleep_until(next);
        // Eight requests per second triggered public throttling in the first capture.
        // Space out page requests too, then slow this client further after a 429.
        next = Clock::now() + spacing;
        std::string body;
        check(curl_easy_setopt(c, CURLOPT_URL, url.c_str()));
        check(curl_easy_setopt(c, CURLOPT_WRITEFUNCTION, collect));
        check(curl_easy_setopt(c, CURLOPT_WRITEDATA, &body));
        check(curl_easy_perform(c));
        long status = 0;
        check(curl_easy_getinfo(c, CURLINFO_RESPONSE_CODE, &status));
        if (status == 429) {
            spacing = std::min(spacing * 2, 2400ms);
            next = Clock::now() + spacing * 4;
        }
        if (status != 200)
            throw TransportError("HTTP " + std::to_string(status));
        return Json::parse(body);
    }
    std::string escape(const std::string &value) {
        std::unique_ptr<char, decltype(&curl_free)> encoded(curl_easy_escape(c, value.c_str(), 0),
                                                            curl_free);
        if (!encoded)
            throw std::bad_alloc();
        return encoded.get();
    }
    void send(const std::string &message) {
        size_t sent = 0;
        check(curl_ws_send(c, message.data(), message.size(), &sent, 0, CURLWS_TEXT));
        if (sent != message.size())
            throw TransportError("short subscription write");
    }
    void subscribe(Tape &out, const std::vector<std::string> &ids, Deadline stop, size_t &books) {
        check(curl_easy_setopt(c, CURLOPT_URL, stream.c_str()));
        check(curl_easy_setopt(c, CURLOPT_CONNECT_ONLY, 2L));
        check(curl_easy_perform(c));
        send(Json{{"assets_ids", ids}, {"type", "market"}, {"initial_dump", true}}.dump());
        pollfd socket{-1, POLLIN, 0};
        check(curl_easy_getinfo(c, CURLINFO_ACTIVESOCKET, &socket.fd));
        auto ping = Clock::now(), last = ping;
        std::string msg;
        while (Clock::now() < stop) {
            pm::check_deadline();
            if (Clock::now() - last > 25s)
                throw TransportError("idle WebSocket");
            if (Clock::now() - ping >= 9s) {
                send("PING");
                ping = Clock::now();
            }
            char buf[65536];
            size_t n = 0;
            const curl_ws_frame *frame = nullptr;
            auto rc = curl_ws_recv(c, buf, sizeof buf, &n, &frame);
            if (rc == CURLE_AGAIN) {
                poll(&socket, 1, 100);
                continue;
            }
            check(rc);
            if (!frame || frame->flags & CURLWS_CLOSE)
                throw TransportError("socket closed");
            if (frame->flags & (CURLWS_PING | CURLWS_PONG))
                continue;
            last = Clock::now();
            msg.append(buf, n);
            if (msg.size() > 15000000)
                throw TransportError("oversized frame");
            if (frame->bytesleft || frame->flags & CURLWS_CONT)
                continue;
            if (msg != "PONG") {
                auto data = Json::parse(msg);
                if (!data.is_array())
                    data = Json::array({data});
                for (const auto &event : data) {
                    if (event.at("event_type") == "book")
                        ++books;
                    out.write({"P", event});
                }
            }
            msg.clear();
        }
    }
};
size_t polymarket(Tape &out, const Labels &markets, Deadline stop) {
    std::vector<std::string> ids;
    for (auto &[id, label] : markets)
        ids.push_back(id);
    size_t books = 0;
    while (Clock::now() < stop) {
        pm::check_deadline();
        try {
            Client{}.subscribe(out, ids, stop, books);
        } catch (const TransportError &e) {
            std::cerr << "Polymarket gap: " << e.what() << '\n';
            out.write({"gap", "P", "", e.what()});
            std::this_thread::sleep_for(2s);
        }
    }
    return books;
}
size_t sample(Tape &out, const std::vector<std::string> &ids, Deadline stop, Time start) {
    Client http;
    std::map<std::string, TradeWindow> windows;
    size_t books = 0;
    for (auto &id : ids)
        windows.try_emplace(id, start);
    while (Clock::now() < stop) {
        pm::check_deadline();
        for (auto &id : ids) {
            if (Clock::now() >= stop)
                break;
            try {
                auto code = http.escape(id);
                auto book = http.get(kalshi + code + "/orderbook?depth=0");
                out.write({"K", id, book.at("orderbook_fp")});
                ++books;
                auto &w = windows.at(id);
                Time requested = utc();
                auto url = kalshi + "trades?limit=1000&is_block_trade=false&ticker=" + code +
                           "&min_ts=" + std::to_string(w.since());
                std::string cursor;
                std::vector<Json> trades;
                do {
                    auto page =
                        http.get(url + (cursor.empty() ? "" : "&cursor=" + http.escape(cursor)));
                    for (const auto &trade : page.at("trades")) {
                        if (trade.at("ticker") != id)
                            throw std::runtime_error("unexpected ticker");
                        trades.push_back(trade);
                    }
                    cursor = page.value("cursor", "");
                    if (!cursor.empty() && (Clock::now() >= stop || trades.size() >= 50000))
                        throw TransportError("incomplete trade window");
                } while (!cursor.empty());
                // Only advance deduplication after a whole newest-first page chain has arrived.
                for (auto it = trades.rbegin(); it != trades.rend(); ++it)
                    if (w.accept(*it))
                        out.write({"T", *it});
                w.advance(requested);
            } catch (const TransportError &e) {
                std::cerr << id << " gap: " << e.what() << '\n';
                out.write({"gap", "K", id, e.what()});
                std::this_thread::sleep_for(1s);
            }
        }
    }
    return books;
}
int positive(const std::string &arg) {
    if (arg.empty() || arg.find_first_not_of("0123456789") != std::string::npos)
        throw std::invalid_argument("expected decimal integer");
    return std::stoi(arg);
}
int run(int argc, char **argv) {
    if (argc < 3 || argc > 4)
        throw std::invalid_argument("usage: record NEW.gz SECONDS [MARKETS_PER_VENUE]");
    int seconds = positive(argv[2]), n = argc == 4 ? positive(argv[3]) : 6;
    // Larger universes can exceed the 15-second freshness window between full polls.
    if (seconds < 1 || seconds > 86400 || n < 1 || n > 20)
        throw std::invalid_argument("expected 1..86400 seconds and 1..20 markets");
    Client http;
    auto ids =
        kalshi_ids(http.get(kalshi + "trades?limit=1000&is_block_trade=false").at("trades"), n);
    auto labels = poly_ids(http.get(gamma), n);
    if (ids.empty() || labels.empty())
        throw std::runtime_error("no active markets");
    Tape out(argv[1]);
    auto start = utc();
    out.write({"markets", ids, labels});
    auto stop = Clock::now() + std::chrono::seconds(seconds);
    auto p = std::async(std::launch::async, polymarket, std::ref(out), std::cref(labels), stop);
    auto k = sample(out, ids, stop, start);
    auto books = p.get();
    out.finish();
    std::cout << "Kalshi snapshots " << k << ", Polymarket snapshots " << books << '\n';
    return k && books ? 0 : 1;
}
} // namespace
int main(int argc, char **argv) {
    pm::arm_deadline();
    if (curl_global_init(CURL_GLOBAL_DEFAULT) != CURLE_OK)
        return 1;
    int rc = 1;
    try {
        rc = run(argc, argv);
    } catch (const std::exception &e) {
        std::cerr << e.what() << '\n';
    }
    curl_global_cleanup();
    return rc;
}
