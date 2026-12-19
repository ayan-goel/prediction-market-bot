# Public market scan · December 18, 2026

See the [six-hour pilot](2026-12-18) for the later WebSocket run and paper results.

**The strongest candidate for a longer recording was Kalshi’s contract on Hampton winning by over 12.5 points.** Its median quoted spread was 3¢ over 148 usable seconds, with only 15 contracts of median depth on the thinner side. Fifteen observed prints totaled 401.8 contracts. That warrants measuring fill probability and adverse price moves before drawing any conclusion about returns.

## Selected observations

| Venue and selected side | Window | Median spread | Median depth | Observed volume | Usable seconds |
|---|---|---:|---:|---:|---:|
| Kalshi KXNCAAWBSPREAD-26DEC18HAMPNCCU-HAMP13 | A | 3¢ | 15 | 401.80 | 148 / 150 |
| Polymarket UConn–Florida Atlantic over 67.5 | A | 2.4¢ | 27 | 0 | 149 / 150 |
| Polymarket Cincinnati–Alabama over 54.5 | A | 1¢ | 28,945.86 | 28,952.86 | 139 / 150 |
| Kalshi KX30YRRATE15M-26DEC181400-00 | B | 24¢ | 9.74 | 1,520.83 | 24 / 120 |
| Kalshi KXPLATINUM15M-26DEC181400-00 | B | 1.5¢ | 4.50 | 20,144.52 | 20 / 120 |
| Polymarket UConn–Florida Atlantic over 67.5 | B | 1.5¢ | 21.33 | 0 | 120 / 120 |

The 24¢ outlier on the 15-minute 30-year Treasury yield contract came from **five** two-sided snapshots in the final seconds before 19:00 UTC. Their spreads were 26¢, 28¢, 19¢, 10¢ and 24¢. A sampled quote can carry across multiple one-second observations. A high count of usable seconds does not imply independent observations. The UConn total had zero observed trades on the selected outcome in both windows despite thousands of level changes.

## Capture evidence

| Window, UTC | Markets per venue | Kalshi snapshots / prints | Polymarket snapshots / applied changes / prints | Detected gaps |
|---|---:|---:|---:|---:|
| [A · 18:56:34–18:59:05](2026-12-18.tsv) | 12 | 526 / 15,808 | 66 / 14,562 / 54 | 20 Kalshi HTTP 429s |
| [B · 18:59:36–19:01:36](2026-12-18-repeat.tsv) | 8 | 200 / 1,397 | 34 / 6,467 / 24 | 0 |

The first run used a 125 ms HTTP interval. After throttling, the second used a 300 ms minimum with adaptive backoff and a smaller universe. Neither run had repeated Kalshi trade IDs within its tape. An independent decimal reconstruction matched Polymarket’s reported best bid and ask after all 13,915 and 6,208 selected price-change batches, respectively. These checks cannot establish complete capture of exchange activity.

The linked TSVs contain all rows, including stale and one-sided markets with no usable spread. The recorder selected a new activity-biased universe at the start of each window. The [method](legacy.md#interpret-a-scan) uses median one-second spreads and median smaller-side depth in contracts or shares. Volume covers the whole capture, even outside two-sided seconds. The venues cover different contracts and outcomes. Comparing these rows does not establish a cross-venue arbitrage.

The next experiment should keep a fixed universe across longer intervals, exclude near-expiry periods from the main cohort, and measure the signed midprice move after each hypothetical fill at 1, 10 and 60 seconds. Use actual fee schedules and conservative order delays before comparing results.
