# Cross Team Total K

**Conditional on all legs filling and common settlement. No qualifying holdout fill.**

## Hypothesis and test

Kalshi may quote the one team’s final score cheaply enough to cover both legs and fees. Buy YES on Kalshi and matching NO on Polymarket before or during the first hour after scheduled start.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. Entries are tested on every relevant change, with a 250 ms delay. Basket results assume the stated payoff floor. Full and partial episodes are counted separately. The $1 payout assumes common grading. Voids, postponements, corrections and a missed second leg can leave losses.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 42 | 0 |
| Filled entries | 14 | 0 |
| Closed or matched | 14 | 0 |
| Still open | 0 | 0 |
| Event groups | 5 | 0 |
| Profitable fraction | 100.0% | — |
| Fees | $1.70 | $0.00 |
| Net on closed or matched positions | $0.40 | $0.00 |
| After outstanding principal at risk | $0.40 | $0.00 |
| After another 1¢ per contract | −$1.00 | $0.00 |
| Realized drawdown | $0.00 | $0.00 |
| Peak committed | $69.60 | $0.00 |
| Dollar-hours | 166.28 | 0.00 |
| Return on peak capital | 0.6% | — |
| Annualized on deployed dollar-time | 2,091.5% | — |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

| Opportunity | Development | Holdout |
|---|---:|---:|
| Pairs or baskets mapped | 82 | 0 |
| Simultaneously quoted | 82 | 0 |
| Gross episodes | 290 | 0 |
| Positive after fees | 47 | 0 |
| Also five units deep | 42 | 0 |
| Survived 250 ms | 27 | 0 |
| Survived 1 s | 17 | 0 |
| Partial matches at 250 ms | 13 | 0 |
| Shared-leg conflicts | 13 | 0 |
| Mean gross duration, ms | 2207.10 | — |
| Longest gross duration, ms | 81,079.29 | 0.00 |
| Maximum gross gap, ¢ | 7.000 | 0.000 |
| Maximum net gap at size, ¢ | 4.280 | 0.000 |
| Maximum bottleneck depth at net gap | 1,508.00 | 0.00 |

## What would change the verdict

Require independent games with net fills in both periods, matched final settlements and a margin that survives execution stress.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

No matched entry in the new recording.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
