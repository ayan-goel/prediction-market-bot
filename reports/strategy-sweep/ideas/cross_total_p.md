# Cross Total P

**Conditional on all legs filling and common settlement. One extra cent per contract erases the holdout profit.**

## Hypothesis and test

Polymarket may quote the combined final score cheaply enough to cover both legs and fees. Buy YES on Polymarket and matching NO on Kalshi before or during the first hour after scheduled start.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. Entries are tested on every relevant change, with a 250 ms delay. Basket results assume the stated payoff floor. Full and partial episodes are counted separately. The $1 payout assumes common grading. Voids, postponements, corrections and a missed second leg can leave losses.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 418 | 9 |
| Filled entries | 97 | 1 |
| Closed or matched | 97 | 1 |
| Still open | 0 | 0 |
| Event groups | 32 | 1 |
| Profitable fraction | 100.0% | 100.0% |
| Fees | $11.46 | $0.15 |
| Net on closed or matched positions | $2.46 | $0.05 |
| After outstanding principal at risk | $2.46 | $0.05 |
| After another 1¢ per contract | −$7.24 | −$0.05 |
| Realized drawdown | $0.00 | $0.00 |
| Peak committed | $457.64 | $4.95 |
| Dollar-hours | 1,235.51 | 12.14 |
| Return on peak capital | 0.5% | 1.1% |
| Annualized on deployed dollar-time | 1,746.6% | 3,795.3% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

| Opportunity | Development | Holdout |
|---|---:|---:|
| Pairs or baskets mapped | 419 | 179 |
| Simultaneously quoted | 402 | 179 |
| Gross episodes | 3179 | 88 |
| Positive after fees | 493 | 9 |
| Also five units deep | 418 | 9 |
| Survived 250 ms | 237 | 1 |
| Survived 1 s | 143 | 0 |
| Partial matches at 250 ms | 138 | 4 |
| Shared-leg conflicts | 140 | 0 |
| Mean gross duration, ms | 8021.42 | 7432.44 |
| Longest gross duration, ms | 403,356.05 | 113,745.54 |
| Maximum gross gap, ¢ | 14.000 | 6.000 |
| Maximum net gap at size, ¢ | 11.056 | 3.466 |
| Maximum bottleneck depth at net gap | 4,135.00 | 491.84 |

## What would change the verdict

Require independent games with net fills in both periods, matched final settlements and a margin that survives execution stress.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

No matched entry in the new recording.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
