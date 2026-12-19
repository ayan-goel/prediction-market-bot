# Cross Total K

**Conditional on all legs filling and common settlement. No qualifying holdout fill.**

## Hypothesis and test

Kalshi may quote the combined final score cheaply enough to cover both legs and fees. Buy YES on Kalshi and matching NO on Polymarket before or during the first hour after scheduled start.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. Entries are tested on every relevant change, with a 250 ms delay. Basket results assume the stated payoff floor. Full and partial episodes are counted separately. The $1 payout assumes common grading. Voids, postponements, corrections and a missed second leg can leave losses.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 744 | 0 |
| Filled entries | 112 | 0 |
| Closed or matched | 112 | 0 |
| Still open | 0 | 0 |
| Event groups | 29 | 0 |
| Profitable fraction | 100.0% | — |
| Fees | $12.85 | $0.00 |
| Net on closed or matched positions | $3.20 | $0.00 |
| After outstanding principal at risk | $3.20 | $0.00 |
| After another 1¢ per contract | −$8.00 | $0.00 |
| Realized drawdown | $0.00 | $0.00 |
| Peak committed | $541.90 | $0.00 |
| Dollar-hours | 1,392.49 | 0.00 |
| Return on peak capital | 0.6% | — |
| Annualized on deployed dollar-time | 2,013.7% | — |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

| Opportunity | Development | Holdout |
|---|---:|---:|
| Pairs or baskets mapped | 419 | 179 |
| Simultaneously quoted | 402 | 179 |
| Gross episodes | 3003 | 94 |
| Positive after fees | 762 | 0 |
| Also five units deep | 744 | 0 |
| Survived 250 ms | 418 | 0 |
| Survived 1 s | 263 | 0 |
| Partial matches at 250 ms | 264 | 0 |
| Shared-leg conflicts | 306 | 0 |
| Mean gross duration, ms | 7266.28 | 12817.89 |
| Longest gross duration, ms | 197,105.69 | 120,534.60 |
| Maximum gross gap, ¢ | 11.000 | 2.000 |
| Maximum net gap at size, ¢ | 8.122 | 0.000 |
| Maximum bottleneck depth at net gap | 3,704.76 | 0.00 |

## What would change the verdict

Require independent games with net fills in both periods, matched final settlements and a margin that survives execution stress.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

No matched entry in the new recording.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
