# Logic Sides Above

**Conditional on all legs filling and common settlement. One extra cent per contract erases the holdout profit.**

## Hypothesis and test

Both sides of a two-team game with a common winner rule may trade above par. Buy every NO for a combined cost below $1 per leg less $1 overall.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. Entries are tested on every relevant change, with a 250 ms delay. Basket results assume the stated payoff floor. Full and partial episodes are counted separately. The floor assumes normal settlement. Fair price rulings and partial fills can lose money.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 382 | 79 |
| Filled entries | 31 | 3 |
| Closed or matched | 31 | 3 |
| Still open | 0 | 0 |
| Event groups | 31 | 3 |
| Profitable fraction | 100.0% | 100.0% |
| Fees | $3.61 | $0.29 |
| Net on closed or matched positions | $1.49 | $0.06 |
| After outstanding principal at risk | $1.49 | $0.06 |
| After another 1¢ per contract | −$1.61 | −$0.24 |
| Realized drawdown | $0.00 | $0.00 |
| Peak committed | $143.61 | $9.95 |
| Dollar-hours | 329.76 | 14.32 |
| Return on peak capital | 1.0% | 0.6% |
| Annualized on deployed dollar-time | 3,968.3% | 3,658.7% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

| Opportunity | Development | Holdout |
|---|---:|---:|
| Pairs or baskets mapped | 283 | 158 |
| Simultaneously quoted | 248 | 150 |
| Gross episodes | 1282 | 886 |
| Positive after fees | 218 | 124 |
| Also five units deep | 382 | 79 |
| Survived 250 ms | 111 | 3 |
| Survived 1 s | 77 | 1 |
| Partial matches at 250 ms | 188 | 53 |
| Shared-leg conflicts | 80 | 0 |
| Mean gross duration, ms | 13986.07 | 3020.42 |
| Longest gross duration, ms | 3,236,739.07 | 338,682.90 |
| Maximum gross gap, ¢ | 19.000 | 26.000 |
| Maximum net gap at size, ¢ | 16.006 | 22.936 |
| Maximum bottleneck depth at net gap | 11,458.21 | 4,627.00 |

## What would change the verdict

Require complete synchronized fills across multiple independent events after costs.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

No matched entry in the new recording.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
