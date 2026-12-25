# Reproduce the MLB experiment

From the repository root, use the locked Python environment. No keys, paid APIs or GPU are required. The first command below enters the research directory.

```bash
cd research
uv run --frozen pytest -q baseball weather/test_markets.py weather/test_pricing.py
uv run --frozen python -m baseball.evaluate ../reports/baseball/games.tsv ../captures/mlb-replay
diff -u ../reports/baseball/summary.json ../captures/mlb-replay/summary.json
```

The checked-in extract is sufficient for fitting, scoring and replay. Different NumPy builds may differ in the last decimal places. To rebuild it from the public sources, use a fresh cache directory. Repeating the download resumes from cached replies. The sample builder itself runs offline and fails if a required reply is missing.

```bash
uv run --frozen python -m baseball.archive ../captures/mlb-raw
uv run --frozen python -m baseball.sample ../captures/mlb-raw ../captures/mlb-rebuilt.tsv
diff -u ../reports/baseball/games.tsv ../captures/mlb-rebuilt.tsv
```

## Sources and timing

- MLB Stats API [team codes](https://statsapi.mlb.com/api/v1/teams?sportId=1&season=2026) and [regular-season schedule with first pitch](https://statsapi.mlb.com/api/v1/schedule?sportId=1&season=2026&gameType=R&hydrate=gameInfo). Use the scheduled start in Eastern time, away code and home code to form the event ID. Use the home contract only. Skip ambiguous games, including both rows of a suspended game. Do not substitute a neighboring start time.
- Kalshi [historical markets](https://api.elections.kalshi.com/trade-api/v2/historical/markets?series_ticker=KXMLBGAME&limit=1000), [events](https://api.elections.kalshi.com/trade-api/v2/events?tickers=KXMLBGAME-26AUG242140PHISEA) and [one-minute candles](https://api.elections.kalshi.com/trade-api/v2/historical/markets/KXMLBGAME-26AUG242140PHISEA-SEA/candlesticks?start_ts=1787620200&end_ts=1787620260&period_interval=1). Check the original game time in the rule, first pitch after both quote timestamps, market open and close, final resolution and agreement of cash payout with MLB's score. Use only exact minute closes. Never carry a missing quote forward or back.
- Kalshi [fee changes](https://api.elections.kalshi.com/trade-api/v2/series/fee_changes?series_ticker=KXMLBGAME&show_historical=true), [general schedule](https://kalshi.com/docs/kalshi-fee-schedule.pdf) and [rounding](https://docs.kalshi.com/getting_started/fee_rounding). Start from the effective series rate and apply any archived event overrides. The series multiplier dropped to 0.5 on August 7 UTC, but an event can still specify 1. The taker charge is rate × 5 × price × (1 − price), using the direct-member rounding convention from the [earlier fee research](../weather/markets.md#fees). The forecast never uses the fee as an input.

## Reading the files

- [games.tsv](games.tsv) stores the verified sample including warm-up games. Times are Unix seconds. The decision is 1,800 seconds before the scheduled start. The two pairs of YES quotes are in dollars at decision and 60 seconds later. `NA` denotes an unavailable price. The outcome is 1 if the home team scores more runs than the away team.
- [summary.json](summary.json) contains training means and population standard deviations, fitted weights and holdout results. The first weight is the intercept. The next six adjust midpoint log odds using home minus away differences in win fraction, runs scored and runs allowed, first for 10 prior games and then for up to 40. Both windows use only verified, already settled games on earlier Eastern dates. The season record returned by MLB for the target game is never used.
- [decisions.tsv](decisions.tsv) contains every held-out forecast. A selected side with `filled=False` failed the next-minute check. Zero cash flow is assigned to rejected and skipped trades. Dollar columns cover the full five contracts. The field `filled` means only that the price check passed.

These are final historical records, so later corrections to schedules, scores or event metadata cannot be ruled out. The join uses postgame information for verification and scoring. A live process would need to record the schedule, fee terms, book depth and data arrival times as observed.
