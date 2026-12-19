# Cross Spread K

**Conditional on all legs filling and common settlement. No qualifying holdout fill.**

## Hypothesis and test

Kalshi may quote the full-game spread cheaply enough to cover both legs and fees. Buy YES on Kalshi and matching NO on Polymarket before or during the first hour after scheduled start.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. Entries are tested on every relevant change, with a 250 ms delay. Basket results assume the stated payoff floor. Full and partial episodes are counted separately. The $1 payout assumes common grading. Voids, postponements, corrections and a missed second leg can leave losses.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 631 | 4 |
| Filled entries | 150 | 0 |
| Closed or matched | 150 | 0 |
| Still open | 0 | 0 |
| Event groups | 31 | 0 |
| Profitable fraction | 100.0% | — |
| Fees | $18.03 | $0.00 |
| Net on closed or matched positions | $3.64 | $0.00 |
| After outstanding principal at risk | $3.64 | $0.00 |
| After another 1¢ per contract | −$11.36 | $0.00 |
| Realized drawdown | $0.00 | $0.00 |
| Peak committed | $706.53 | $0.00 |
| Dollar-hours | 1,855.43 | 0.00 |
| Return on peak capital | 0.5% | — |
| Annualized on deployed dollar-time | 1,717.1% | — |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

| Opportunity | Development | Holdout |
|---|---:|---:|
| Pairs or baskets mapped | 884 | 349 |
| Simultaneously quoted | 856 | 348 |
| Gross episodes | 3673 | 224 |
| Positive after fees | 702 | 4 |
| Also five units deep | 631 | 4 |
| Survived 250 ms | 364 | 0 |
| Survived 1 s | 255 | 0 |
| Partial matches at 250 ms | 192 | 1 |
| Shared-leg conflicts | 214 | 0 |
| Mean gross duration, ms | 11873.68 | 28113.80 |
| Longest gross duration, ms | 1,239,453.86 | 403,489.00 |
| Maximum gross gap, ¢ | 23.000 | 4.300 |
| Maximum net gap at size, ¢ | 20.338 | 2.102 |
| Maximum bottleneck depth at net gap | 2,810.00 | 241.00 |

## What would change the verdict

Require independent games with net fills in both periods, matched final settlements and a margin that survives execution stress.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

No matched entry in the new recording.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
