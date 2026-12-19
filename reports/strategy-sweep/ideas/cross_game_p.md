# Cross Game P

**Conditional on all legs filling and common settlement. One extra cent per contract erases the holdout profit.**

## Hypothesis and test

Polymarket may quote the game winner cheaply enough to cover both legs and fees. Buy YES on Polymarket and matching NO on Kalshi before or during the first hour after scheduled start.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. Entries are tested on every relevant change, with a 250 ms delay. Basket results assume the stated payoff floor. Full and partial episodes are counted separately. The $1 payout assumes common grading. Voids, postponements, corrections and a missed second leg can leave losses.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 171 | 5 |
| Filled entries | 24 | 1 |
| Closed or matched | 24 | 1 |
| Still open | 0 | 0 |
| Event groups | 24 | 1 |
| Profitable fraction | 100.0% | 100.0% |
| Fees | $2.65 | $0.15 |
| Net on closed or matched positions | $0.78 | $0.00 |
| After outstanding principal at risk | $0.78 | $0.00 |
| After another 1¢ per contract | −$1.62 | −$0.10 |
| Realized drawdown | $0.00 | $0.00 |
| Peak committed | $109.26 | $5.00 |
| Dollar-hours | 303.41 | 12.74 |
| Return on peak capital | 0.7% | 0.0% |
| Annualized on deployed dollar-time | 2,246.5% | 35.8% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

| Opportunity | Development | Holdout |
|---|---:|---:|
| Pairs or baskets mapped | 217 | 119 |
| Simultaneously quoted | 207 | 116 |
| Gross episodes | 598 | 114 |
| Positive after fees | 108 | 5 |
| Also five units deep | 171 | 5 |
| Survived 250 ms | 70 | 1 |
| Survived 1 s | 46 | 0 |
| Partial matches at 250 ms | 79 | 4 |
| Shared-leg conflicts | 46 | 0 |
| Mean gross duration, ms | 14702.71 | 9326.97 |
| Longest gross duration, ms | 602,648.13 | 140,719.31 |
| Maximum gross gap, ¢ | 8.000 | 4.000 |
| Maximum net gap at size, ¢ | 5.108 | 1.042 |
| Maximum bottleneck depth at net gap | 11,974.59 | 365.23 |

## What would change the verdict

Require independent games with net fills in both periods, matched final settlements and a margin that survives execution stress.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

No matched entry in the new recording.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
