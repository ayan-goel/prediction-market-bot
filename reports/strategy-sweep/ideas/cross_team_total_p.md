# Cross Team Total P

**Conditional on all legs filling and common settlement. No qualifying holdout fill.**

## Hypothesis and test

Polymarket may quote the one team’s final score cheaply enough to cover both legs and fees. Buy YES on Polymarket and matching NO on Kalshi before or during the first hour after scheduled start.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. Entries are tested on every relevant change, with a 250 ms delay. Basket results assume the stated payoff floor. Full and partial episodes are counted separately. The $1 payout assumes common grading. Voids, postponements, corrections and a missed second leg can leave losses.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 33 | 0 |
| Filled entries | 10 | 0 |
| Closed or matched | 10 | 0 |
| Still open | 0 | 0 |
| Event groups | 4 | 0 |
| Profitable fraction | 100.0% | — |
| Fees | $1.23 | $0.00 |
| Net on closed or matched positions | $0.42 | $0.00 |
| After outstanding principal at risk | $0.42 | $0.00 |
| After another 1¢ per contract | −$0.58 | $0.00 |
| Realized drawdown | $0.00 | $0.00 |
| Peak committed | $49.58 | $0.00 |
| Dollar-hours | 116.75 | 0.00 |
| Return on peak capital | 0.8% | — |
| Annualized on deployed dollar-time | 3,152.6% | — |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

| Opportunity | Development | Holdout |
|---|---:|---:|
| Pairs or baskets mapped | 82 | 0 |
| Simultaneously quoted | 82 | 0 |
| Gross episodes | 414 | 0 |
| Positive after fees | 42 | 0 |
| Also five units deep | 33 | 0 |
| Survived 250 ms | 14 | 0 |
| Survived 1 s | 6 | 0 |
| Partial matches at 250 ms | 18 | 0 |
| Shared-leg conflicts | 4 | 0 |
| Mean gross duration, ms | 19869.03 | — |
| Longest gross duration, ms | 227,142.96 | 0.00 |
| Maximum gross gap, ¢ | 6.000 | 0.000 |
| Maximum net gap at size, ¢ | 3.378 | 0.000 |
| Maximum bottleneck depth at net gap | 1,000.00 | 0.00 |

## What would change the verdict

Require independent games with net fills in both periods, matched final settlements and a margin that survives execution stress.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

No matched entry in the new recording.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
