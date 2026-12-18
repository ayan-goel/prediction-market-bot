# Prediction market research

C++20 records live Kalshi and Polymarket market data and simulates passive quotes. Python discovers markets and analyzes liquidity, inventory, fees and post-fill moves. **Paper only.** There is no exchange order client, balance query or portfolio access.

See the [initial short scans](reports/README.md) and [roadmap](ROADMAP.md). The former Coinbase implementation is in git history at `c11348e`.

## Build and test

Use Linux or macOS with a C++20 compiler, CMake 3.22+, nlohmann-json 3.10+, zlib, OpenSSL 3 and **libcurl 8.16+ built with WSS**. Check for WSS with `curl-config --protocols`. The Ubuntu 24.04 system curl is too old. This builds an isolated copy using OpenSSL on Ubuntu.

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

With a suitable libcurl already installed, omit the dependency build and prefix. For offline analysis only, pass `-DBUILD_RECORDER=OFF` to skip curl entirely. Tests run offline. The signing test generates temporary keys in memory.

## Run the daily pilot

Use [uv](https://docs.astral.sh/uv/) with Python 3.11+. The commands below run from the repository root. Use a fresh capture folder for each session. Keep the same manifest for comparisons during the day and start a new manifest for a new trading day.

```bash
uv sync --project research --frozen
SIMULATE="$PWD/build/simulate" uv run --project research --frozen pytest -q research
mkdir -p captures
uv run --project research --frozen research/universe.py captures/day.jsonl
```

Use a secret manager to set `KALSHI_API_KEY_ID` and `KALSHI_PRIVATE_KEY` (unencrypted PEM) in the recorder environment. Use a read-only key. Do not pass credentials on the command line or commit them. [Kalshi authentication](https://docs.kalshi.com/getting_started/api_keys) signs only the fixed WebSocket GET handshake. Ed25519 signs the message directly and RSA uses PSS with SHA-256. The private key stays local. The client sends only fixed market subscriptions and heartbeat messages. A signature cannot select a different API path. The discovery subprocess and offline sweep deliberately drop Kalshi environment variables.

```bash
umask 077
ulimit -c 0
research/.venv/bin/python research/session.py "$PWD/build/record" captures/day.jsonl captures/run 21600
```

The wrapper periodically appends new listings. Run `build/record captures/day.jsonl captures/run 21600` directly for a static universe. The recorder accepts 1–86,400 seconds. Startup and subscription time count toward the window. Broad captures can require many gigabytes. Check free space before starting. During capture, inspect `health.tsv` for coverage, reconnects, free MiB, risk reservations, marked P&L and kill state. A 15-second disk check ends capture with roughly 4 GiB left. Send SIGINT for a clean recording stop. Create an empty file named `KILL` in the run folder to stop all virtual quotes while continuing to record.

### Coverage and recovery

- Kalshi uses paginated open markets excluding multi-event and RFQ contracts. The daily set includes singles with positive trailing 24-hour volume. The [order book](https://docs.kalshi.com/websockets/orderbook-updates) and [public trade](https://docs.kalshi.com/websockets/public-trades) subscriptions share a socket per 1,000 tickers. A NO bid maps to a complementary YES offer. Sequence checks apply per subscription.
- Polymarket uses [keyset pagination](https://docs.polymarket.com/api-reference/markets/list-markets-keyset-pagination) across active, open, order-accepting binary books. The [market channel](https://docs.polymarket.com/api-reference/wss/market) subscribes to one outcome per binary pair to avoid double counting, with up to 500 tokens per socket. Updates replace absolute size, and zero removes the level. Replay tracks publisher epochs and token sequences where available.
- On a disconnect or detected discontinuity, the entire affected group loses its quotes and book state. A new subscription obtains replacement snapshots. Missing trades are not backfilled. Snapshot counts, affected market gaps and socket restarts are distinct measures.
- Every 15 minutes the wrapper checks the newest four Kalshi pages and 20 Polymarket pages. Every sixth check revisits the full catalogs. Refresh time adds to this cadence. Appended rows can receive data immediately after subscription but are excluded from daily scoring and quoting. The first census fixes cohort membership, displayed minimum sizes, expiry estimates and fee parameters. Short-lived listings can be missed.

### Strategy and controls

The [same engine](src/pilot.cpp) runs live and in replay. It warms up for three minutes, then re-ranks every five minutes using only observations received so far. It selects up to 20 markets with at least six eligible ten-second samples and five prints. The score discounts half the median spread by peak maker fees and adverse signed 60-second moves. It favors frequent prints and turnover relative to depth. No quotes are opened within an hour of estimated expiry. For Kalshi the earlier of expected expiration and close is used. Polymarket uses the listed end date. These dates can precede actual event resolution.

The default fair value is the imbalance-weighted microprice, skewed by 0.2¢ per unit of inventory. The pluggable `FairValue` function accepts optional reference and hedge inputs for later research. The strategy joins existing prices only with at least 0.25¢ expected margin beyond maker fees. A 4¢ midpoint shock from the current one-second anchor pauses quotes for 30 seconds. Once holding inventory it seeks a passive exit. Partial inventory below minimum size can remain open.

Virtual orders have 250 ms entry and cancellation delay. Displayed size on arrival sits ahead. Opposing prints deplete that queue, cancellations grant no priority, and a print through the limit clears the queue. Trades older than two seconds on receipt or more than a second ahead of the local clock cannot fill. This model can miss executions or overstate them when prints and book changes arrive out of order. It omits hidden size, market impact, settlement, inventory funding and forced liquidation.

Five-unit quotes reserve up to ten contracts per market and 100 across the portfolio, including pending cancellations. A $10 marked loss halts quoting for the rest of the run. Treat a run as one risk day. Restarting creates a fresh virtual account. Longs mark to bid, shorts to ask. A missing exit side uses the worst binary payout, so an interruption can trigger the kill switch. A halt cancels virtual orders and leaves inventory marked.

### Fees and outcomes

The [Kalshi schedule](https://kalshi.com/docs/kalshi-fee-schedule.pdf) and public series metadata determine maker fees. Standard singles have zero maker fees. Series with maker fees apply 0.0175 × multiplier × quantity × price × (1 − price). The engine rounds the fee up to a microdollar and aligns the signed balance change to $0.0001 per [direct-member rules](https://docs.kalshi.com/getting_started/fee_rounding). It conservatively omits partial-fill rounding refunds. Unknown series are excluded. Event-specific overrides and mid-session changes are not modeled. [Polymarket makers](https://docs.polymarket.com/trading/fees) pay zero fees. Taker rates are metadata only. The strategy never crosses, and assumes no rebates or incentives.

## Analyze and replay

```bash
uv run --project research --frozen research/analysis.py captures/run captures/results
build/simulate captures/run captures/replay
uv run --project research --frozen research/sweep.py "$PWD/build/simulate" captures/run captures/grid \
  --latency-ms 250 500 --edge-c 0.25 0.5 --skew-c 0.2
```

[Analysis](research/analysis.py) streams the gzip TSV tape and reads native summaries. The tape columns are receipt microseconds, zero-based manifest index, event kind, exchange microseconds for prints, then signed price and size pairs in millionths. Positive prices are bids or taker buys. Negative prices are asks or taker sells. S replaces the book, D changes size, U sets absolute size, T is a trade, G invalidates the book, X halts quoting and E marks completion. The receipt clock is monotonic anchored to UTC. Use `events(path)` for raw events and `fills(path)` for virtual executions with market IDs. Replay requires a clean end marker.

- `stats.tsv` and `fills.tsv` contain native per-market results and virtual fills. Cash includes fees. Marked P&L includes open positions. Do not subtract fees or post-fill moves twice.
- `scores.tsv` contains every market. `candidates.tsv` shows the highest 50 scores. `inventory.tsv` covers every filled market. `summary.json` and `paper.png` give venue and portfolio results. `results.tsv` compares sweep runs on identical events.
- Spread is the lower median of eligible ten-second samples. Smaller-side touch depth uses 16 logarithmic bins per doubling. Frequency counts all observed trades per hour. A proxy assumes a touch fill for each qualifying opposing print, ignoring queue position. A separate measure uses only simulated fills. Both report signed midpoint changes and fee-adjusted future midpoint minus fill price, with signs reversed for sells, at 1, 10 and 60 seconds. Missing horizons and intervals crossing gaps are omitted. Means weight each observation equally.
- The research ranking requires 50% eligible coverage, at least 30 completed 60-second proxy observations and depth of five or more. It takes the smaller 10- and 60-second net proxy markout capped at half the median spread, then weights for frequency, turnover, sample count, coverage and gaps. This screen uses the completed window. It cannot serve as an out-of-sample performance estimate. Test candidates on new days before drawing conclusions.

The original [small public sample workflow](reports/legacy.md) remains available with `record_rest`, `scan` and `backtest`. Those tools use a separate JSON tape and illustrative fees.
