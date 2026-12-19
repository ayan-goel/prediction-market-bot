# Cross Game K

**Conditional on all legs filling and common settlement. One extra cent per contract erases the holdout profit.**

## Hypothesis and test

Kalshi may quote the game winner cheaply enough to cover both legs and fees. Buy YES on Kalshi and matching NO on Polymarket before or during the first hour after scheduled start.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. Entries are tested on every relevant change, with a 250 ms delay. Basket results assume the stated payoff floor. Full and partial episodes are counted separately. The $1 payout assumes common grading. Voids, postponements, corrections and a missed second leg can leave losses.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 173 | 4 |
| Filled entries | 28 | 1 |
| Closed or matched | 28 | 1 |
| Still open | 0 | 0 |
| Event groups | 28 | 1 |
| Profitable fraction | 100.0% | 100.0% |
| Fees | $3.23 | $0.02 |
| Net on closed or matched positions | $0.96 | $0.01 |
| After outstanding principal at risk | $0.96 | $0.01 |
| After another 1¢ per contract | −$1.84 | −$0.09 |
| Realized drawdown | $0.00 | $0.00 |
| Peak committed | $129.09 | $4.99 |
| Dollar-hours | 362.47 | 13.91 |
| Return on peak capital | 0.7% | 0.2% |
| Annualized on deployed dollar-time | 2,329.0% | 648.6% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

| Opportunity | Development | Holdout |
|---|---:|---:|
| Pairs or baskets mapped | 217 | 119 |
| Simultaneously quoted | 207 | 116 |
| Gross episodes | 905 | 186 |
| Positive after fees | 167 | 4 |
| Also five units deep | 173 | 4 |
| Survived 250 ms | 72 | 1 |
| Survived 1 s | 44 | 0 |
| Partial matches at 250 ms | 74 | 3 |
| Shared-leg conflicts | 44 | 0 |
| Mean gross duration, ms | 16901.20 | 22678.04 |
| Longest gross duration, ms | 402,200.43 | 461,325.22 |
| Maximum gross gap, ¢ | 11.000 | 2.300 |
| Maximum net gap at size, ¢ | 8.070 | 1.130 |
| Maximum bottleneck depth at net gap | 18,265.84 | 99.00 |

## What would change the verdict

Require independent games with net fills in both periods, matched final settlements and a margin that survives execution stress.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

1 entries, 1 closed or matched. Conditional basket value was $0.00 including fees on closed positions. Total fees across all orders were $0.10. Hit rate was 100.0%, drawdown $0.00 and peak capital $5.00. After charging outstanding principal and 1¢ extra per unit, the result was −$0.10.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
