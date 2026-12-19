# Historical calibration · December 1–17, 2026 UTC

**The 90¢ favorite signal merits a live depth check.** At Kalshi candle asks it earned an indicative $22.30 in training and $25.75 on holdout. Charging one additional cent per contract turned training negative (−$16.55). On holdout that cost left $7.40, or **−$1.75 without the best entry day**. The 95¢ rule lost money on holdout. Shorting cheap YES contracts lost money in both periods.

These calculations use public history only. No depth, queue or latency evidence supports a fill. **Keep all variants out of execution rankings.**

## Forecasts

Training covers December 1–12 and holdout covers December 13–17. Both the price observation and the final outcome must fall in the same UTC window. No model was fit or threshold tuned. The curve takes each market's first eligible forecast. The [calibration table](calibration.tsv) also scores each category, time to scheduled cutoff and 10-point probability bin separately. Do not sum across horizons.

![YES outcome rates versus forecasts by venue and period](curve.png)

| First forecasts | Train markets | Holdout markets | Holdout events | Forecast YES | Actual YES | Brier | Calibration gap |
|---|---:|---:|---:|---:|---:|---:|---:|
| Kalshi | 2,709 | 1,104 | 976 | 45.40% | 45.65% | .167 | 3.46 pp |
| Kalshi crypto | 2,270 | 942 | 942 | 49.57% | 49.89% | .178 | 3.25 pp |
| Kalshi indices | 210 | 89 | 8 | 9.18% | 8.99% | .083 | 6.03 pp |
| Kalshi weather | 229 | 73 | 26 | 35.66% | 35.62% | .131 | 12.35 pp |
| Polymarket | 506 | 194 | 18 | 29.58% | 28.35% | .028 | 2.66 pp |
| Polymarket crypto | 264 | 109 | 10 | 45.32% | 43.12% | .018 | 3.46 pp |
| Polymarket weather | 242 | 85 | 8 | 9.39% | 9.41% | .041 | 3.02 pp |

All rates and scores above use holdout. Brier is mean squared probability error. Calibration gap is the market-weighted mean absolute difference between each bin's mean forecast and observed rate. Lower is better for both. Market mix matters. On Polymarket 164 of 194 holdout forecasts were in the two outer bins. Each middle bin had at most eight observations. Event counts group strikes together, but related assets, cities and neighboring times can still move together.

| Holdout category | Minutes to cutoff, far to near | Markets in that order | Mean YES forecast (%) | Observed YES (%) |
|---|---|---|---|---|
| Kalshi crypto | 10 / 5 / 1 | 942 / 942 / 491 | 49.6 / 51.0 / 48.8 | 49.9 / 49.9 / 49.5 |
| Kalshi indices | 720 / 360 / 60 | 69 / 77 / 37 | 8.8 / 10.2 / 21.6 | 8.7 / 7.8 / 21.6 |
| Kalshi weather | 719 / 359 / 59 | 72 / 17 / 13 | 36.1 / 40.6 / 45.6 | 36.1 / 35.3 / 46.2 |
| Polymarket crypto | 720 / 360 / 60 | 108 / 101 / 103 | 45.7 / 46.7 / 47.2 | 43.5 / 44.6 / 45.6 |
| Polymarket weather | 720 / 360 / 60 | 63 / 83 / 81 | 9.5 / 9.7 / 9.9 | 9.5 / 9.6 / 9.9 |

## Indicative Kalshi scenarios

Each rule takes its first qualifying sample per instrument, holds five contracts to final settlement and pays the taker fee. Thresholds use the YES midpoint. Buy at the ask, or sell by buying NO at one dollar minus the YES bid. Fade means sell a favorite. Each rule and window stands alone. The same market can appear in different scenarios.

| All horizons | Train n | Train net | Holdout n | Holdout wins | Gross | Fees | Net | Net with 1¢ extra | Peak cash | Dollar-hours |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Buy ≥90¢ | 777 | $22.30 | 367 | 360 | $30.03 | $4.28 | $25.75 | $7.40 | $24.37 | 712 |
| Buy ≥95¢ | 629 | $12.46 | 299 | 294 | −$1.26 | $1.63 | −$2.89 | −$17.84 | $19.75 | 388 |
| Sell ≤10¢ | 1,134 | −$45.31 | 451 | 433 | −$22.37 | $4.50 | −$26.87 | −$49.42 | $150.75 | 5,965 |
| Sell ≤5¢ | 876 | −$14.05 | 360 | 353 | −$5.49 | $2.03 | −$7.52 | −$25.52 | $93.51 | 3,620 |
| Fade ≥90¢ | 777 | −$46.60 | 367 | 7 | −$33.29 | $4.49 | −$37.77 | −$56.12 | $2.09 | 53 |
| Fade ≥95¢ | 629 | −$23.70 | 299 | 5 | −$0.78 | $1.76 | −$2.54 | −$17.49 | $0.80 | 15 |

Only the training columns use earlier dates. The [ledger](ledger.tsv) includes the ≤60 and >60 minute windows. Buying ≥90¢ in the last hour returned $24.81 on 363 holdout cases. The earlier rule had just six. Of the 367 all-horizon cases, 358 were crypto. Eight weather contracts accounted for 585 of 712 dollar-hours. The net return on $1,774.25 in cumulative outlay was 1.45%, with $14.98 realized drawdown. Net divided by deployed dollar-hours times 8,760 gives a mechanical 31,676% annualized rate. Minute-long exposures inflate that number. Idle cash, repeatable capacity and compounding are absent. A new, latency-tested order-book sample is needed.

## Data and reproduction

- [Kalshi markets](https://docs.kalshi.com/api-reference/market/get-markets) and [candles](https://docs.kalshi.com/api-reference/market/batch-get-market-candlesticks) supply finalized binary results matching $0 or $1 settlement and exact closing bids and asks inside (0,1). Skip locked, crossed and one-sided quotes. One-minute bars cover BTC and ETH 15-minute contracts. Hourly bars cover S&P 500 and Nasdaq-100 closing ranges and daily highs in New York, Miami, Philadelphia, Chicago, Austin, Denver and Los Angeles. Ticker times set the crypto and 4 pm Eastern index clocks. Weather rules specify 11:59 pm local even where the administrative close came 61 minutes later. Never count backward from an early close.
- The [fee model](../../../docs/methods.md) uses verified standard quadratic series with multiplier one and no listed fee changes during the window. Round 0.07 × quantity × price × (1 − price) up to a microdollar, then round the total debit up to $0.0001. No rebates or event overrides. Include fees in cash tied up until settlement. Drawdown uses settlement P&L only. Day diagnostics use UTC entry dates.
- [Polymarket Gamma](https://gamma-api.polymarket.com/events) supplies closed, resolved binary markets and YES token IDs. Daily BTC and ETH above-strike events use 17:00 UTC. NYC and London highs use the listed 12:00 UTC end date, which can precede the end of weather observation. Require a resolved status and final 0/1 prices. [Price history](https://docs.polymarket.com/market-data/prices-order-books) provides one price per bucket. Allow a full hour after its timestamp and skip missing or endpoint prices. Without paired historical bids and asks, all 18 trading variants remain unpriced.
- [Coverage](coverage.tsv) counts markets through verification, then candidate observations. Of 4,710 verified Kalshi markets and 748 Polymarket markets, 3,813 and 700 contributed prices. Across three horizons each, 308 observations fell outside their partition and 4,932 lacked valid prices. This leaves 11,134 [forecasts](observations.tsv). Excluding unresolved outcomes and missing quotes can bias the sample. The settled-only query cannot measure outstanding exposure across the full universe. Included scenarios have no outstanding contracts.
- [Entries](entries.tsv) record the instrument, event, outcome, forecast and dollar amounts by scenario. Times are Unix seconds. In observations, bid and ask are ten-thousandths of a dollar. Compare the variants separately under the [protocol](../protocol.md). Their overlap and the short window preclude independent significance claims.

Run from the repository root. The first command replays the included observations offline. The second fetches the same fixed sample with a local response cache while the exchanges still serve it.

```bash
research/.venv/bin/python research/edge/calibration.py reports/strategy-sweep/calibration
research/.venv/bin/python research/edge/calibration.py reports/strategy-sweep/calibration --cache captures/calibration
research/.venv/bin/python -m pytest -q research/edge/test_calibration.py
```
