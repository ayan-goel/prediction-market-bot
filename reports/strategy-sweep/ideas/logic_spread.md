# Logic Spread

**Conditional on all legs filling and common settlement. No qualifying holdout fill.**

## Hypothesis and test

Winning margins for one team and period may violate price ordering. Buy YES at the lower strike and NO at the next higher strike for less than $1.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. Entries are tested on every relevant change, with a 250 ms delay. Basket results assume the stated payoff floor. Full and partial episodes are counted separately. The floor assumes normal settlement. Fair price rulings and partial fills can lose money.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 176 | 14 |
| Filled entries | 22 | 0 |
| Closed or matched | 22 | 0 |
| Still open | 0 | 0 |
| Event groups | 10 | 0 |
| Profitable fraction | 100.0% | — |
| Fees | $2.67 | $0.00 |
| Net on closed or matched positions | $1.91 | $0.00 |
| After outstanding principal at risk | $1.91 | $0.00 |
| After another 1¢ per contract | −$0.29 | $0.00 |
| Realized drawdown | $0.00 | $0.00 |
| Peak committed | $83.86 | $0.00 |
| Dollar-hours | 219.67 | 0.00 |
| Return on peak capital | 2.3% | — |
| Annualized on deployed dollar-time | 7,612.7% | — |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

| Opportunity | Development | Holdout |
|---|---:|---:|
| Pairs or baskets mapped | 7753 | 3703 |
| Simultaneously quoted | 5422 | 2532 |
| Gross episodes | 521 | 220 |
| Positive after fees | 135 | 64 |
| Also five units deep | 176 | 14 |
| Survived 250 ms | 74 | 0 |
| Survived 1 s | 42 | 0 |
| Partial matches at 250 ms | 76 | 2 |
| Shared-leg conflicts | 52 | 0 |
| Mean gross duration, ms | 2510.98 | 1077.27 |
| Longest gross duration, ms | 95,492.11 | 70,419.62 |
| Maximum gross gap, ¢ | 18.000 | 64.000 |
| Maximum net gap at size, ¢ | 14.582 | 42.462 |
| Maximum bottleneck depth at net gap | 4,016.00 | 207.01 |

## What would change the verdict

Require repeated net gaps across independent events after fees and delayed fills.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

No matched entry in the new recording.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
