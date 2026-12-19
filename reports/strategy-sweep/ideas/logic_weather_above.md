# Logic Weather Above

**Conditional on all legs filling and common settlement. No qualifying holdout fill.**

## Hypothesis and test

Temperature ranges covering every reported value for one station and day may trade above par. Buy every NO for a combined cost below $1 per leg less $1 overall.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. Entries are tested on every relevant change, with a 250 ms delay. Basket results assume the stated payoff floor. Full and partial episodes are counted separately. The floor assumes normal settlement. Fair price rulings and partial fills can lose money.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 2 | 0 |
| Filled entries | 0 | 0 |
| Closed or matched | 0 | 0 |
| Still open | 0 | 0 |
| Event groups | 0 | 0 |
| Profitable fraction | — | — |
| Fees | $0.00 | $0.00 |
| Net on closed or matched positions | $0.00 | $0.00 |
| After outstanding principal at risk | $0.00 | $0.00 |
| After another 1¢ per contract | $0.00 | $0.00 |
| Realized drawdown | $0.00 | $0.00 |
| Peak committed | $0.00 | $0.00 |
| Dollar-hours | 0.00 | 0.00 |
| Return on peak capital | — | — |
| Annualized on deployed dollar-time | — | — |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

| Opportunity | Development | Holdout |
|---|---:|---:|
| Pairs or baskets mapped | 262 | 1 |
| Simultaneously quoted | 24 | 0 |
| Gross episodes | 3 | 0 |
| Positive after fees | 2 | 0 |
| Also five units deep | 2 | 0 |
| Survived 250 ms | 0 | 0 |
| Survived 1 s | 0 | 0 |
| Partial matches at 250 ms | 2 | 0 |
| Shared-leg conflicts | 0 | 0 |
| Mean gross duration, ms | 309.95 | — |
| Longest gross duration, ms | 736.44 | 0.00 |
| Maximum gross gap, ¢ | 2.000 | 0.000 |
| Maximum net gap at size, ¢ | 1.351 | 0.000 |
| Maximum bottleneck depth at net gap | 20.00 | 0.00 |

## What would change the verdict

Require complete synchronized fills across multiple independent events after costs.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

No matched entry in the new recording.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
