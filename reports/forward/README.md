# Forward paper test

This experiment starts with tomorrow’s high temperature in seven US cities. The question is whether an outside forecast beats Kalshi’s midpoint on quiet contracts, and whether any improvement survives the spread, fees and limited depth. Forecasts are recorded before the answers are known. No historical backfill is allowed.

The live test now also covers sports, news, politics, economics, entertainment, crypto and earthquakes. See the [sources and category scoring guide](sources.md). The first weather snapshot below remains fixed.

## First batch

The [December 25 journal](2026-12-25.jsonl) captures 18 forecasts for December 26 across seven city events. All seven one-contract entries passed the delayed depth check. Total simulated cost including fees was $1.7944. All outcomes were pending when this snapshot was saved. It contains no evidence of profitability.

The last line’s SHA-256 digest, including the newline, is `c7d880165777160ef23c9c05dc0cca1f8b964782714b9bf038a4e6ddabc54773`. The snapshot remains fixed when later scores arrive.

## Record observations

Run from the repository root on Linux or macOS with Python 3.11 or newer. The [collector](../../research/forward/live.py) uses the standard library and public GET requests. It needs no subscription, GPU, exchange credentials or model API.

```bash
python3 research/forward/live.py captures/forward/forecasts.jsonl --all-feeds --loop
```

Omit `--loop` for one pass, or `--all-feeds` for weather-only discovery. Keep the same journal across restarts. Use a single writer. The process checks every 30 minutes while the host is awake and connected. It cannot recreate a missed observation. A durable disk and an always-on host are necessary for continuous coverage. Interrupting it leaves the journal in place.

## Weather rules and shared execution checks

1. **Sample.** Starting at 10 a.m. local time, take the first qualifying batch for tomorrow in Chicago, New York, Philadelphia, Miami, Austin, Denver and Los Angeles. Require an active, unresolved binary contract with at most 1,000 contracts traded in the previous 24 hours and a two-sided, uncrossed book. Skip mismatched city, date, strike, rule or fee terms. Each event contributes at most one batch. One-sided contracts are absent from the comparison.
2. **Forecast.** Read the [NWS hourly forecast](https://www.weather.gov/documentation/services-web-api) for each station’s grid cell. Require every hour of the target local day and a forecast update within the past 12 hours. Center a normal distribution on the highest hourly temperature and fix its standard deviation at 3°F. Integrate the probability of the contract’s integer temperature range. This is an uncalibrated baseline. The Weather Company determines settlement under these rules, so its measured maximum can differ from the NWS forecast target.
3. **Decision.** Record source issue and receipt times, model version, forecast, rule, volume, both prices, displayed sizes and individual book receipt times. Snapshots are sequential. Only quotes received in the last minute can generate an entry. Compare buying YES at the ask and NO at one minus the bid. Require expected profit above 3¢ after the [quadratic taker fee](https://kalshi.com/docs/kalshi-fee-schedule.pdf) of 0.07 × price × (1 − price), rounded up to $0.0001. Pick at most one contract per city-day, with at least two units displayed.
4. **Execution.** Flush the decision to disk before checking the book again. Require a second snapshot 5–90 seconds later with at least two units at the original limit or better. Model a one-unit fill at the original price. Missing or adverse quotes fail the test. Two snapshots cannot prove continuous availability or an actual fill.
5. **Scoring.** After close, require every included contract in the event to have a finalized binary result, a matching dollar payout and a settlement timestamp after the forecast. Pending or disputed batches remain unscored. Compare squared errors for the model and the original midpoint on all included contracts, even passes and rejected entries. The cash result counts only simulated fills held to settlement. Group correlated bins by city-day when evaluating the evidence.

## Audit trail

Each JSON line stores its kind, recording time in Unix seconds, data and the SHA-256 digest of the preceding line. A forecast, its execution check and its eventual score are separate records. A writer lock protects concurrent runs. The collector rejects a broken chain or partial final line. A digest chain alone cannot prove when data was recorded or prevent replacement of an entire file. Preserve independent dated copies.

Tests run offline with `uv run --project research --frozen pytest -q research/forward`. They cover forecast completeness, timing, book depth, fees, restart recovery, resolution and journal integrity.
