# Logic Soccer Above

**Conditional on all legs filling and common settlement. No qualifying holdout fill.**

## Hypothesis and test

Two wins and a draw for the same regulation result may trade above par. Buy every NO for a combined cost below $1 per leg less $1 overall.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. Entries are tested on every relevant change, with a 250 ms delay. Basket results assume the stated payoff floor. Full and partial episodes are counted separately. The floor assumes normal settlement. Fair price rulings and partial fills can lose money.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 3 | 0 |
| Filled entries | 1 | 0 |
| Closed or matched | 1 | 0 |
| Still open | 0 | 0 |
| Event groups | 1 | 0 |
| Profitable fraction | 100.0% | — |
| Fees | $0.05 | $0.00 |
| Net on closed or matched positions | $0.00 | $0.00 |
| After outstanding principal at risk | $0.00 | $0.00 |
| After another 1¢ per contract | −$0.15 | $0.00 |
| Realized drawdown | $0.00 | $0.00 |
| Peak committed | $10.00 | $0.00 |
| Dollar-hours | 24.45 | 0.00 |
| Return on peak capital | 0.0% | — |
| Annualized on deployed dollar-time | 17.9% | — |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

| Opportunity | Development | Holdout |
|---|---:|---:|
| Pairs or baskets mapped | 77 | 10 |
| Simultaneously quoted | 74 | 10 |
| Gross episodes | 22 | 0 |
| Positive after fees | 4 | 0 |
| Also five units deep | 3 | 0 |
| Survived 250 ms | 3 | 0 |
| Survived 1 s | 2 | 0 |
| Partial matches at 250 ms | 0 | 0 |
| Shared-leg conflicts | 2 | 0 |
| Mean gross duration, ms | 1522.92 | — |
| Longest gross duration, ms | 5,967.71 | 0.00 |
| Maximum gross gap, ¢ | 2.000 | 0.000 |
| Maximum net gap at size, ¢ | 0.010 | 0.000 |
| Maximum bottleneck depth at net gap | 76.71 | 0.00 |

## What would change the verdict

Require complete synchronized fills across multiple independent events after costs.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

No matched entry in the new recording.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
