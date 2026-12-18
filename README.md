# Prediction market research

C++20 tools to record public Kalshi and Polymarket data, rank observed liquidity and replay a passive strategy offline. No exchange login, API keys, account access or order submission. The only network client is in `record`. The live-order stub always throws.

See the [sample results](reports/README.md) and [roadmap](ROADMAP.md). The former Coinbase implementation is in git history at `c11348e`.

## Build and test

Use Linux or macOS with a C++20 compiler, CMake 3.22+, nlohmann-json 3.10+, zlib and **libcurl 8.16+ built with WSS**. Check for WSS with `curl-config --protocols`. The Ubuntu 24.04 system curl is too old. This builds an isolated copy using OpenSSL on Ubuntu.

```bash
sudo apt-get install build-essential cmake ninja-build nlohmann-json3-dev zlib1g-dev libssl-dev curl xz-utils
mkdir -p build/deps
curl -fsSL https://curl.se/download/curl-8.24.0.tar.xz -o build/deps/curl.tar.xz
echo 'fc2186817a3966cc99567da5d7284bcd5ed0538d654a634f666ebeeeebe4b174  build/deps/curl.tar.xz' | sha256sum -c -
tar -xf build/deps/curl.tar.xz -C build/deps
cmake -S build/deps/curl-8.24.0 -B build/deps/lib -G Ninja \
  -DCMAKE_INSTALL_PREFIX="$PWD/build/deps/prefix" -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_TESTING=OFF -DBUILD_CURL_EXE=OFF -DCURL_USE_LIBPSL=OFF -DCURL_USE_OPENSSL=ON
cmake --build build/deps/lib --target install -j4
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH="$PWD/build/deps/prefix"
cmake --build build -j4
ctest --test-dir build --output-on-failure
```

With a suitable libcurl already installed, omit the dependency build and prefix. For offline analysis only, pass `-DBUILD_RECORDER=OFF` to skip curl entirely. All tests are local and use deterministic fixtures.

## Record and inspect

```bash
build/record sample.gz 120 8
build/scan sample.gz spread > sample.tsv
build/scan sample.gz volume
build/scan sample.gz depth
build/backtest sample.gz "$(awk -F '\t' 'NR==2 {print $11}' sample.tsv)"
```

The output file must be new. Request 1–86,400 seconds and up to 20 markets per venue (default 6). Allow time for discovery and the final HTTP request. The universe stays fixed, so a contract can close during a run. Stderr reports transport gaps. Exit success requires snapshots from both venues. Check coverage per market before relying on a sample.

- **Kalshi** selects the most frequent tickers from 1,000 recent non-block trades, excluding KXMVE combinations. [WebSockets require authentication](https://docs.kalshi.com/websockets/websocket-connection). The recorder polls [all book levels](https://docs.kalshi.com/api-reference/market/get-market-orderbook) and [public prints](https://docs.kalshi.com/api-reference/market/get-trades) sequentially per ticker. A NO bid becomes a YES ask at the complementary price. HTTP calls are spaced at least 300 ms apart with extra backoff after 429s. Polls overlap by 10 seconds and deduplicate by trade ID. Publication delays, the final partial interval and changes between snapshots can leave events unobserved.
- **Polymarket** selects two-sided binary contracts accepting orders from the first 100 active Gamma results by descending 24-hour volume. It subscribes to the first outcome of each via the [public market channel](https://docs.polymarket.com/api-reference/wss/market). Snapshots replace the book. Absolute price changes set or delete levels. Replay ignores complementary token updates and invalidates a discontinuous sequence until a fresh snapshot arrives. It counts observed last-trade messages for the selected token only. Reconnects cannot recover missed prints.

The tape is gzip-compressed newline JSON. Each line contains `[1, receipt_us, payload]`. Receipt time is UTC anchored to a monotonic clock at serialization. The first payload maps tickers and token IDs to labels. K holds a full fixed-point book, T a Kalshi trade, P a raw Polymarket event and gap a transport interruption. A null payload marks clean completion. Replay checks the version, clock ordering, end marker and gzip integrity. Truncated captures fail closed. Inspect raw rows with `gzip -dc sample.gz | head`.

## Interpret a scan

The tab-separated report ranks by median spread in cents, breaking ties by median depth and then volume. Use the last column as the backtest ID. Depth is the smaller displayed quantity at the best bid and ask. Volume sums observed contracts or shares over the capture, including periods with no valid book. It is neither dollar turnover nor a 24-hour figure.

Each second, replay samples the most recent uncrossed, two-sided book updated within 15 seconds. This avoids overweighting rapid updates and drops stale quotes, including quiet markets whose orders might still be resting. The seconds column counts usable samples. NA means none qualified. Snapshots, applied updates, prints and gaps are event counts. A wide spread with little depth, short coverage or no prints deserves skepticism.

## Paper simulation

Implement `pm::Strategy::quote` in [paper.hpp](src/paper.hpp). A decision is one passive order or cancellation. Prices and quantities use millionths, times use microseconds, and cash is in dollars. The view reserves fields for fair value, a matched hedge price and a news blackout. External signals and cross-market execution remain future work.

The example joins the bid for one contract, then offers acquired inventory at the ask. It uses a 100 ms entry and cancel delay, a 10-contract cap, a $5 UTC daily loss cap and **illustrative 10 bp fees on notional**. These are experiment inputs in `Limits`, not venue fee schedules. The simulator checks position again when a quote arrives. A kill clears pending and resting orders until a new run. It marks longs at the bid and shorts at the ask.

Only opposite-side prints after arrival can fill an order. The model puts displayed volume ahead at entry, assigns no priority benefit from cancellations and treats a print through the limit as clearing that queue. It drops orders during stale or invalid books. The simulator processes receipts in order, so batching, clock skew and late prints can bias fills. It omits settlement, market impact, tick validation, portfolio netting and actual fee rounding. A marked open position is unrealized. Use the baseline to test mechanics, not to estimate expected earnings.
