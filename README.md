# Prediction market bot

Record Kalshi and Polymarket order books, run a virtual market maker and replay the same trades to test different assumptions.

**Paper only.** The Kalshi key signs a market data connection. The bot has no exchange order client and never reads your balance.

[Weather holdout](reports/weather) · [Strategy catalog](reports/strategy-sweep) · [Independent test](reports/replication) · [First pilot](reports/2026-12-18)

## Quick start

Use C++20, CMake, zlib, nlohmann-json, OpenSSL 3, libcurl 8.16+ with WSS and [uv](https://docs.astral.sh/uv/). See [setup](docs/setup.md) for Ubuntu dependencies and offline builds.

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j2
ctest --test-dir build --output-on-failure
uv sync --project research --frozen
```

## Run a paper session

Set `KALSHI_API_KEY_ID` and `KALSHI_PRIVATE_KEY` through a secret manager. These commands select the day’s markets and run for 30 minutes. Use a new output directory for each run.

```bash
mkdir -p captures
uv run --project research --frozen research/universe.py captures/day.jsonl
research/.venv/bin/python research/session.py build/record captures/day.jsonl captures/run 1800
```

Watch `captures/run/health.tsv` for data gaps, disk space and paper P&L. Create `captures/run/KILL` to stop quoting while recording continues.

## Analyze and replay

```bash
uv run --project research --frozen research/analysis.py captures/run captures/results
build/simulate captures/run captures/replay
uv run --project research --frozen research/sweep.py build/simulate captures/run captures/grid
```

Start with `summary.json`, `paper.png` and `candidates.tsv` in the results folder. The ranking estimates how prices moved after trades. Only the simulated fills count toward paper P&L.

## Project layout

- [src](src) contains the C++ recorder, order books, quote strategy, portfolio limits and replay engine.
- [research](research) contains Python market discovery, reference pricing, analysis and parameter sweeps.
- [tests](tests) covers the native code. Python tests live alongside the research scripts.
- [reports](reports) contains recorded findings. See [methods](docs/methods.md) for assumptions and [external pricing](docs/references.md) for the optional strategy.
