# Prediction market strategy engine

A C++ and Python engine for testing strategies on Kalshi and Polymarket. Record live order books and trades, replay the same market events under different assumptions, or paper trade against live feeds.

**Paper only.** The recorder uses a read-only Kalshi key for market data. Positions, fills and cash balances exist in the simulator. The engine has no exchange order client.

**Hard stop.** All project work and live collection stop at 11:59 p.m. Eastern on January 24, 2027 (04:59 UTC on January 25). [stop_epoch.txt](strategies/forward/stop_epoch.txt) is the single Unix timestamp for Python and C++. Do not extend it without explicit clearance. Any authorized change requires rebuilding native recorders and redeploying all service copies. The archive is retained.

## Repository guide

| Folder | What lives there |
| --- | --- |
| [Trading engine](engine) | C++ order books, market data, simulation, settlement and shared Python tools |
| [Strategies](strategies) | A folder per strategy with code, tests, data notes, results and current status |
| [Research reports](reports) | Historical evidence, including the [125-rule catalog](strategies/edge/rules) and [quiet-book replay](strategies/slow) |
| [Build and run](docs/setup.md) | Dependencies, tests and replay commands |

**Current finding.** No reliable after-fee edge yet. Four passive fills in a follow-up college replay made $0.52. Assuming 100 contracts ahead instead of ten reduced that to two fills and a $0.05 loss. [Canceling on price changes](strategies/slow#quote-lifetime-check-december-28) left one losing fill. [College ratings](strategies/college) still trailed closing prices. [Small liquidity quotes](strategies/rewards) did not project a payout in the sampled books.

## What you can test

| Question | Where to start |
| --- | --- |
| Would a market maker still earn the spread if its quotes arrived 250 ms later? | [Replay a capture](#replay-a-capture) with different entry and cancellation delays. |
| Does a signal survive fees, available depth and unresolved positions? | [Strategy research](strategies/edge) covers order flow, favorites, related contracts and cross-venue price gaps. See the [reproduction guide](reports/strategy-sweep/reproduce.md). |
| Does an outside forecast improve on the market price? | Compare [timestamped estimates](docs/references.md) against the order book or run the [MLB](reports/baseball) and [weather](reports/weather) backtests on resolved markets. |

The [C++ portfolio engine](strategies/market_making/pilot.cpp) runs both live paper sessions and offline replays. It estimates how much displayed size is ahead of each virtual quote, uses trades to reduce that queue, and tracks fees, inventory limits and a loss stop. The default policy estimates fair value from the best bid and ask and their relative sizes, then adjusts for inventory.

The [Python research tools](engine/python) build market lists, compare strategies and evaluate forecasts on held-out data. Some historical studies have only minute prices. Those studies can measure forecast error and estimate returns at quoted prices, but they cannot establish how many contracts would have filled.

## Follow the live forecast test

The [forward test](strategies/forward) records forecasts, timestamped inputs and displayed sizes before settlement. The [paper service](strategies/README.md#running-the-research) runs delayed taker checks and a separate one-hour passive quote test. New weather and crypto entries are paused. Previously logged positions still get scored. All other models are retained for evaluation.

## Try an offline backtest

With [uv](https://docs.astral.sh/uv/) and Python 3.11+, refit the MLB model and score the held-out games using the data included in the repository. This example needs no exchange keys or C++ build.

```bash
(cd research && uv run --frozen python -m baseball.evaluate ../reports/baseball/games.tsv ../captures/mlb-replay)
```

Compare the forecasts and simulated returns in `captures/mlb-replay/` with the [published results](reports/baseball). On 747 held-out games, the model slightly underperformed Kalshi’s midpoint and lost $20.74 after fees.

## Run a paper session

Follow the [build instructions](docs/setup.md) for C++20, CMake, a WebSocket-enabled libcurl and Python 3.11+ with [uv](https://docs.astral.sh/uv/). For replay alone, configure CMake with `-DBUILD_RECORDER=OFF` and skip to the next section if you already have a capture.

For live data, supply `KALSHI_API_KEY_ID` and `KALSHI_PRIVATE_KEY` through a secret manager. From the repository root, create a market list and record 30 minutes of activity.

```bash
mkdir -p captures
uv run --project research --frozen research/universe.py captures/day.jsonl
research/.venv/bin/python research/session.py build/record captures/day.jsonl captures/run 1800
```

Use a fresh output directory for every run. Watch `captures/run/health.tsv` for feed gaps. To halt virtual quoting while the recording continues, create `captures/run/KILL`. The wrapper checks public results for open positions. Unresolved positions remain in the reported equity at their marked value.

## Replay a capture

The commands below use the recording from the previous step. Full order-book recordings stay local. The [reports](reports) contain results and selected data extracts.

```bash
build/simulate captures/run captures/baseline
uv run --project research --frozen research/sweep.py build/simulate captures/run captures/grid \
  --latency-ms 250 500 --edge-c 0.25 0.50 --skew-c 0.2
uv run --project research --frozen research/analysis.py captures/run captures/results
```

- **Baseline** writes simulated fills and per-market statistics to `captures/baseline/`.
- **Sweep** compares four combinations of delay and minimum expected margin, holding the inventory adjustment fixed. Read `captures/grid/results.tsv`.
- **Analysis** summarizes the original paper session in `captures/results/summary.json` and `paper.png`. The candidate rankings measure price behavior. A high rank does not imply a profitable fill.

## Results so far

In the [independent paper test](reports/replication), the selective quoting policy produced 348 simulated fills and lost $5.39 after fees and verified payouts. Eighteen markets still had open positions. The [broader strategy sweep](reports/strategy-sweep) found no repeatable edge after costs.

See [how fills, risk limits and settlement work](docs/methods.md) before interpreting a backtest. Hidden liquidity, missed trades and the market impact of a real order can all change the result.
