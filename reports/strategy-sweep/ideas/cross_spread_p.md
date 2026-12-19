# Cross Spread P

**Conditional on all legs filling and common settlement. No qualifying holdout fill.**

## Hypothesis and test

Polymarket may quote the full-game spread cheaply enough to cover both legs and fees. Buy YES on Polymarket and matching NO on Kalshi before or during the first hour after scheduled start.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. Entries are tested on every relevant change, with a 250 ms delay. Basket results assume the stated payoff floor. Full and partial episodes are counted separately. The $1 payout assumes common grading. Voids, postponements, corrections and a missed second leg can leave losses.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 893 | 2 |
| Filled entries | 168 | 0 |
| Closed or matched | 168 | 0 |
| Still open | 0 | 0 |
| Event groups | 32 | 0 |
| Profitable fraction | 100.0% | — |
| Fees | $19.83 | $0.00 |
| Net on closed or matched positions | $3.98 | $0.00 |
| After outstanding principal at risk | $3.98 | $0.00 |
| After another 1¢ per contract | −$12.82 | $0.00 |
| Realized drawdown | $0.00 | $0.00 |
| Peak committed | $796.38 | $0.00 |
| Dollar-hours | 2,119.80 | 0.00 |
| Return on peak capital | 0.5% | — |
| Annualized on deployed dollar-time | 1,645.0% | — |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

| Opportunity | Development | Holdout |
|---|---:|---:|
| Pairs or baskets mapped | 884 | 349 |
| Simultaneously quoted | 856 | 348 |
| Gross episodes | 5044 | 305 |
| Positive after fees | 1060 | 2 |
| Also five units deep | 893 | 2 |
| Survived 250 ms | 490 | 0 |
| Survived 1 s | 332 | 0 |
| Partial matches at 250 ms | 263 | 0 |
| Shared-leg conflicts | 322 | 0 |
| Mean gross duration, ms | 9106.94 | 25750.57 |
| Longest gross duration, ms | 631,300.31 | 115,867.53 |
| Maximum gross gap, ¢ | 12.000 | 3.000 |
| Maximum net gap at size, ¢ | 9.348 | 0.216 |
| Maximum bottleneck depth at net gap | 6,294.78 | 161.00 |

## What would change the verdict

Require independent games with net fills in both periods, matched final settlements and a margin that survives execution stress.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

No matched entry in the new recording.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
