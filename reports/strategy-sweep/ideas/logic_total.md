# Logic Total

**Conditional on all legs filling and common settlement. No qualifying holdout fill.**

## Hypothesis and test

Score totals for one game, period and scoring unit may violate price ordering. Buy YES at the lower strike and NO at the next higher strike for less than $1.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. Entries are tested on every relevant change, with a 250 ms delay. Basket results assume the stated payoff floor. Full and partial episodes are counted separately. The floor assumes normal settlement. Fair price rulings and partial fills can lose money.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 108 | 22 |
| Filled entries | 14 | 0 |
| Closed or matched | 14 | 0 |
| Still open | 0 | 0 |
| Event groups | 10 | 0 |
| Profitable fraction | 100.0% | — |
| Fees | $1.59 | $0.00 |
| Net on closed or matched positions | $0.58 | $0.00 |
| After outstanding principal at risk | $0.58 | $0.00 |
| After another 1¢ per contract | −$0.82 | $0.00 |
| Realized drawdown | $0.00 | $0.00 |
| Peak committed | $59.47 | $0.00 |
| Dollar-hours | 153.81 | 0.00 |
| Return on peak capital | 1.0% | — |
| Annualized on deployed dollar-time | 3,281.8% | — |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

| Opportunity | Development | Holdout |
|---|---:|---:|
| Pairs or baskets mapped | 7371 | 3262 |
| Simultaneously quoted | 5485 | 2986 |
| Gross episodes | 397 | 437 |
| Positive after fees | 162 | 212 |
| Also five units deep | 108 | 22 |
| Survived 250 ms | 40 | 0 |
| Survived 1 s | 32 | 0 |
| Partial matches at 250 ms | 45 | 2 |
| Shared-leg conflicts | 26 | 0 |
| Mean gross duration, ms | 3062.57 | 8399.50 |
| Longest gross duration, ms | 85,212.01 | 136,826.75 |
| Maximum gross gap, ¢ | 18.000 | 55.000 |
| Maximum net gap at size, ¢ | 14.886 | 52.986 |
| Maximum bottleneck depth at net gap | 4,226.86 | 204.00 |

## What would change the verdict

Require repeated net gaps across independent events after fees and delayed fills.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

No matched entry in the new recording.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
