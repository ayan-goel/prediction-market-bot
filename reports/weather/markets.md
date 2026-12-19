# Daily high market data

All 644 city-days from May 1 through July 31, 2026 passed the settlement and partition checks. [markets.tsv](markets.tsv) contains 3,864 contracts, six per event. May and June contribute 427 events and July contributes 217. The data were retrieved on December 19, 2026.

## Matching the NWS report

Every market's primary rule names the target date, place, temperature bounds and National Weather Service Climatological Report (Daily). The event's own settlement link identifies the NWS office and station. The later series description refers to The Weather Company. None of the sampled contracts uses that provider.

| Series | Location in the rules | NWS office / product | Station | Decision UTC |
| --- | --- | --- | --- | --- |
| KXHIGHNY | Central Park, New York | OKX / CLINYC | KNYC | 13:00 |
| KXHIGHCHI | Chicago Midway, IL | LOT / CLIMDW | KMDW | 14:00 |
| KXHIGHPHIL | Philadelphia International Airport | PHI / CLIPHL | KPHL | 13:00 |
| KXHIGHMIA | Miami International Airport | MFL / CLIMIA | KMIA | 13:00 |
| KXHIGHAUS | Austin Bergstrom | EWX / CLIAUS | KAUS | 14:00 |
| KXHIGHDEN | Denver, CO | BOU / CLIDEN | KDEN | 15:00 |
| KXHIGHLAX | Los Angeles Airport, CA | LOX / CLILAX | KLAX | 16:00 |

For example, the [Denver event](https://api.elections.kalshi.com/trade-api/v2/events/KXHIGHDEN-26JUL31) links to [CLIDEN](https://forecast.weather.gov/product.php?site=BOU&product=CLI&issuedby=DEN). The [Iowa Environmental Mesonet archive](https://mesonet.agron.iastate.edu/json/cli.py?station=KDEN&year=2026) associates that product with Denver International Airport. For every station and date the archived CLI high agrees with the contract group's reported high. These archive observations serve only to check labels.

For Philadelphia on May 20, the daily archive links to a report issued after the exchange settled at 11:07 UTC on May 21. The [earlier 06:11 UTC bulletin](https://mesonet.agron.iastate.edu/api/1/nwstext/202605210611-KPHI-CDUS41-CLIPHL) and the [11:46 UTC bulletin](https://mesonet.agron.iastate.edu/api/1/nwstext/202605211146-KPHI-CDUS41-CLIPHL) both give 95°F. The other 643 linked reports predate or coincide with settlement.

The integer °F high in `actual` comes from the event's agreeing `expiration_value` fields. One of 3,864 values was blank. For [KXHIGHNY-26JUN23-T78](https://api.elections.kalshi.com/trade-api/v2/historical/markets/KXHIGHNY-26JUN23-T78), the other five bins and [CLINYC](https://mesonet.agron.iastate.edu/api/1/nwstext/202606240621-KOKX-CDUS41-CLINYC) all give 71°F. The winning less-than-78°F contract paid $1. Each event has six finalized binary markets, with exactly one YES. Every result and payout matches its bounds. `low` and `high` are inclusive, with blanks for open tails. For example, less than 78°F ends at 77°F. `decision` and `settlement` are UTC epoch seconds. Fractional settlement times round up to avoid revealing a label early.

## Quote coverage

The decision is 09:00 local civil time. For each ticker the [historical candles endpoint](https://api.elections.kalshi.com/trade-api/v2/historical/markets/KXHIGHNY-26JUL31-B84.5/candlesticks?start_ts=1785502800&end_ts=1785502860&period_interval=1) returns minute bars indexed by end time. The first two price columns hold YES bid and ask closes at exactly 09:00. The next two hold the closes at exactly 09:01. All prices are dollars. The New York example on July 31 shows $0.55 / $0.56 followed by $0.59 / $0.60.

| Month | Contracts | Missing 09:00 | Missing 09:01 | Both closes present | Both spreads strictly interior and positive |
| --- | ---: | ---: | ---: | ---: | ---: |
| May | 1,302 | 532 | 420 | 662 | 622 |
| June | 1,260 | 521 | 407 | 649 | 616 |
| July | 1,302 | 413 | 293 | 824 | 757 |
| Total | 3,864 | 1,466 | 1,120 | 2,135 | 1,995 |

Both closes appear for at least one bin in 621 city-days. Only 91 city-days have all six 09:00 candles, and 45 have all six at both times. The July counts are 216, 48 and 32 respectively. Every missing price here comes from an absent candle. In a [wider window for the July 31 New York upper tail](https://api.elections.kalshi.com/trade-api/v2/historical/markets/KXHIGHNY-26JUL31-T89/candlesticks?start_ts=1785502500&end_ts=1785503100&period_interval=1), the archive shows 08:59 and 09:01 but skips 09:00. No prior quote was carried forward.

The archive reports 281 zero bids and one $1 ask at 09:00, then 342 zero bids and three $1 asks at 09:01. One additional contract, [KXHIGHPHIL-26MAY13-B78.5](https://api.elections.kalshi.com/trade-api/v2/historical/markets/KXHIGHPHIL-26MAY13-B78.5/candlesticks?start_ts=1778677200&end_ts=1778677260&period_interval=1), shows a crossed $0.11 bid and $0.10 ask at both timestamps. Retain it for the settlement record and exclude those quotes from execution analysis. The final column requires `0 < bid < ask < 1` at each time.

An absent minute or null side stays blank. Literal $0 bids and $1 asks are preserved as book boundaries. They do not support a purchase on the corresponding side. A YES buy uses the ask and a NO buy uses one dollar less the YES bid. The next minute is a delayed price proxy only. Candles supply neither displayed depth nor proof of execution.

## Fees

All seven series reported quadratic fees with multiplier 1. The [historical series fee query](https://api.elections.kalshi.com/trade-api/v2/series/fee_changes?series_ticker=KXHIGHNY&show_historical=true) returned no changes for any series, and none of the 644 events specified an override. The [July 7 fee schedule](https://kalshi.com/docs/kalshi-fee-schedule.pdf) gives the general taker fee before rounding as `0.07 × quantity × price × (1 − price)`. The `rate` field stores the coefficient only. [Kalshi's rounding documentation](https://docs.kalshi.com/getting_started/fee_rounding) distinguishes direct-member precision of $0.0001 from non-direct precision of $0.01. The [May 28 update](https://docs.kalshi.com/changelog) documents the direct-member balance change.

## Reproduction

Run from the repository root with a fresh external cache for this snapshot.

```bash
research/.venv/bin/python research/weather/markets.py ../raw reports/weather/markets.tsv
```

The collector pages through historical markets by series, queries the 92 event tickers per city and checks the 2026 CLI archives. Kalshi's live batch and event candle endpoints returned no archived bars in a July probe. The collector therefore makes one historical request per ticker, prioritizing July, with at least 0.54 seconds between requests and backoff for rate limits. It caches the original JSON locally. Reuse the directory to resume or add `--offline` to reconstruct the TSV from a complete cache. A failed request interrupts the export so a network error cannot masquerade as a missing price.
