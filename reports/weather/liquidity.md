# Weather liquidity evidence

**No verified historical depth.** I found no accessible free source showing the size available to buy these contracts after the decision. Trade prints support a separate activity proxy. They cannot establish that five contracts were available simultaneously, that a study order would have priority, or that the trade would have filled. The execution requirement in the [protocol](protocol.md) remains unmet.

## Observed trading activity

All 368 UTC windows completed across 1,559 pages. Of 644 city-dates, 74 had no matching prints. The counts below cover the seven series before settlement, quote or strategy filters.

| Period | Complete city-dates | City-dates with prints | Unique prints | Tickers with prints | Tickers with ≥5 at one price and side |
| --- | ---: | ---: | ---: | ---: | ---: |
| May | 217 | 193 | 1,401 | 467 | 321 |
| June | 210 | 183 | 1,503 | 430 | 318 |
| July holdout | 217 | 194 | 2,244 | 468 | 337 |
| Total | 644 | 570 | 5,148 | 1,365 | 976 |

The rightmost column counts a ticker once if **any** exact price and taker direction accumulated five contracts. It does not require a match to a strategy’s chosen side or limit. For a cross-check, I queried four individual tickers from 30 seconds before through 90 seconds after the decision, then applied the study window. All 100 trade IDs, timestamps, directions, prices and quantities matched the pooled retrieval. The samples were `KXHIGHPHIL-26MAY15-B73.5` (7), `KXHIGHAUS-26JUN30-B93.5` (28), `KXHIGHDEN-26JUL30-B89.5` (20) and `KXHIGHLAX-26JUL21-B79.5` (45).

## Order-book search

Checked on December 19, 2026 for the May 1–July 31 study.

- Kalshi documents [current order books](https://docs.kalshi.com/api-reference/market/get-market-orderbook) and [real-time incremental updates](https://docs.kalshi.com/websockets/orderbook-updates). Its [historical endpoints](https://docs.kalshi.com/getting_started/historical_data) expose trades and candlesticks. [Archived orders](https://docs.kalshi.com/api-reference/historical/get-historical-orders) are account-specific. None of these provides a public replay of the resting book. A candle’s traded volume cannot measure resting size.
- The public [Kalshi Live Orderbook Alpha Feed](https://huggingface.co/datasets/lerchen3/kalshi-orderbook-alpha/tree/50d081abd394db128fc4557d2f0d76f3ec65c060/data/2026/07/19) has only July 19 in this period, ending before 15:00 UTC. I examined the files starting at 12:51:52, 12:56:52 and 13:56:53 UTC. The 200-market lists at 12:53 and 13:58 and the records spanning 13:00 and 14:00 contain no `KXHIGH` tickers.
- [PMXT](https://archive.pmxt.dev/) lists free hourly files for Kalshi. The archive failed to load, and a [historical book query](https://www.pmxt.dev/docs/api-reference/fetch-order-book) for `KXHIGHNY-26JUL01-T92` returned HTTP 503. I could not verify which markets, snapshots or updates were recorded. This leaves an unresolved source, so the finding applies only to data I could verify.
- [CryptoStruct](https://cryptostruct.com/prediction-markets/kalshi-kxhighny) lists NYC depth back to March, but the target dates require purchase. [TickFoundry](https://tickfoundry.com/kalshi-historical-data/kxhighny) lists NYC history starting September 27. [KacData](https://kacdata.com/kalshi-historical-data) starts September 8. Neither covers the study dates.

## What the prints measure

The [public historical trade API](https://docs.kalshi.com/api-reference/historical/get-historical-trades) covers all three months. Kalshi’s [cutoff](https://api.elections.kalshi.com/trade-api/v2/historical/cutoff) for trade creation was October 21, 2026 at 00:00 UTC when checked. A single collector requested up to 1,000 non-block trades per page across all markets, following each cursor until empty. It spaced requests at least 0.7 seconds apart and backed off on rate limits. A complete window records API pagination success. It does not certify exchange feed completeness.

The query spans decision time through 61 seconds later to guard against differences in whole-second filtering. For each local target date, the collector retains the exact same-day event prefix and timestamps from **09:00:01 through 09:01:00 inclusive**, keeping subsecond precision. That excludes 09:00:00.999999 and 09:01:00.000001.

| Local series | IANA time zone | Decision UTC |
| --- | --- | --- |
| KXHIGHNY, KXHIGHPHIL, KXHIGHMIA | America/New_York | 13:00 |
| KXHIGHCHI, KXHIGHAUS | America/Chicago | 14:00 |
| KXHIGHDEN | America/Denver | 15:00 |
| KXHIGHLAX | America/Los_Angeles | 16:00 |

[liquidity.tsv](liquidity.tsv) contains one row per unique public trade ID. Timestamps are UTC. The lowercase `taker_side` comes from Kalshi’s `taker_outcome_side`, checked against `taker_book_side`. Prices are complementary decimal dollars and `count_fp` is the exact fractional contract count. [liquidity_coverage.tsv](liquidity_coverage.tsv) has a row for each series and date. Only interpret a missing print as zero observed activity when `complete=1`. With `complete=0` the volume is unknown.

The files cover the seven requested series before eligibility checks. Join by ticker to the verified NWS six-bin universe before using a row in the study. After selecting a contract, side and limit from decision-time information alone, `weather.liquidity.proxy_volume` sums counts only for that ticker, the same taker direction and exactly the specified side’s limit in dollars. It excludes better prices, opposite-direction prints and block trades. Five units at different times can meet the proxy threshold. Results conditioned on those subsequent trades are subject to selection bias and cannot support a claim of executable returns.

## Reproduction

Run from the repository root with a dedicated cache outside the repository. The command resumes completed windows. Add `--offline` to rebuild both TSVs from that cache without network access.

```bash
research/.venv/bin/python research/weather/liquidity.py ../windows --out reports/weather
research/.venv/bin/python -m pytest -q research/test_weather_liquidity.py
```
