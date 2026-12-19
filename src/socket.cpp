#include "socket.hpp"
#include "sign.hpp"
#include <curl/curl.h>
#include <memory>
#include <poll.h>
using namespace std::chrono_literals;
namespace pm {
namespace {
void check(CURLcode rc) {
    if (rc != CURLE_OK)
        throw std::runtime_error(curl_easy_strerror(rc));
}
class MarketSocket {
    std::unique_ptr<curl_slist, decltype(&curl_slist_free_all)> headers{nullptr,
                                                                        curl_slist_free_all};
    std::unique_ptr<CURL, decltype(&curl_easy_cleanup)> handle{curl_easy_init(), curl_easy_cleanup};
    CURL *c = handle.get();
    pollfd socket{-1, POLLIN, 0};
    void send(const std::string &text) {
        size_t n = 0;
        check(curl_ws_send(c, text.data(), text.size(), &n, 0, CURLWS_TEXT));
        if (n != text.size())
            throw std::runtime_error("short subscription write");
    }

  public:
    MarketSocket(bool k, const Index &ids) {
        if (!c)
            throw std::runtime_error("curl init");
        // Auth headers are confined to the fixed Kalshi host. TLS verification stays on and
        // redirects stay off so a signed request cannot be replayed to another origin.
        check(curl_easy_setopt(c, CURLOPT_URL,
                               k ? "wss://api.elections.kalshi.com/trade-api/ws/v2"
                                 : "wss://ws-subscriptions-clob.polymarket.com/ws/market"));
        check(curl_easy_setopt(c, CURLOPT_CONNECT_ONLY, 2L));
        check(curl_easy_setopt(c, CURLOPT_TIMEOUT_MS, 12000L));
        check(curl_easy_setopt(c, CURLOPT_NOSIGNAL, 1L));
        // Detect dead TCP peers without recycling a healthy but quiet subscription.
        check(curl_easy_setopt(c, CURLOPT_TCP_KEEPALIVE, 1L));
        check(curl_easy_setopt(c, CURLOPT_TCP_KEEPIDLE, 20L));
        check(curl_easy_setopt(c, CURLOPT_TCP_KEEPINTVL, 10L));
        if (k) {
            for (auto &header : market_headers()) {
                auto list = curl_slist_append(headers.get(), header.c_str());
                if (!list)
                    throw std::bad_alloc();
                headers.release();
                headers.reset(list);
            }
            check(curl_easy_setopt(c, CURLOPT_HTTPHEADER, headers.get()));
        }
        auto rc = curl_easy_perform(c);
        long status = 0;
        curl_easy_getinfo(c, CURLINFO_RESPONSE_CODE, &status);
        if (status && status != 101)
            throw std::runtime_error("handshake status " + std::to_string(status));
        check(rc);
        check(curl_easy_getinfo(c, CURLINFO_ACTIVESOCKET, &socket.fd));
        std::vector<std::string> keys;
        for (auto &[id, index] : ids)
            keys.push_back(id);
        send(subscribe(k, keys).dump());
    }
    void read(std::stop_token stop, bool k, Decoder &decoder, const Emit &emit) {
        auto ping = Clock::now(), last = ping;
        std::string msg;
        while (!stop.stop_requested()) {
            if (Clock::now() - last > 65s)
                throw std::runtime_error("idle socket");
            if (Clock::now() - ping >= 9s) {
                if (k) {
                    size_t sent = 0;
                    check(curl_ws_send(c, "", 0, &sent, 0, CURLWS_PING));
                } else
                    send("PING");
                ping = Clock::now();
            }
            char buf[65536];
            size_t n = 0;
            const curl_ws_frame *frame = nullptr;
            auto rc = curl_ws_recv(c, buf, sizeof buf, &n, &frame);
            if (rc == CURLE_AGAIN) {
                poll(&socket, 1, 250);
                continue;
            }
            check(rc);
            if (!frame || (frame->flags & CURLWS_CLOSE))
                throw std::runtime_error("socket closed");
            last = Clock::now();
            if (frame->flags & (CURLWS_PING | CURLWS_PONG))
                continue;
            msg.append(buf, n);
            if (msg.size() > 64 * 1024 * 1024)
                throw std::runtime_error("oversized websocket message");
            if (frame->bytesleft || frame->flags & CURLWS_CONT)
                continue;
            if (msg != "PONG") {
                auto data = Json::parse(msg);
                auto consume = [&](const Json &j) {
                    if (k)
                        decoder.k(j, emit);
                    else
                        decoder.p(j, emit);
                };
                if (data.is_array()) {
                    for (auto &j : data)
                        consume(j);
                } else
                    consume(data);
            }
            msg.clear();
        }
    }
};
} // namespace
void listen(std::stop_token stop, bool k, const Index &ids, const Emit &emit) {
    Decoder decoder(ids);
    MarketSocket(k, ids).read(stop, k, decoder, emit);
}
} // namespace pm
