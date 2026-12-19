# Logic Sides Below

**Conditional on all legs filling and common settlement. One extra cent per contract erases the holdout profit.**

## Hypothesis and test

Both sides of a two-team game with a common winner rule may trade below par. Buy every YES for a combined cost below $1.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. Entries are tested on every relevant change, with a 250 ms delay. Basket results assume the stated payoff floor. Full and partial episodes are counted separately. The floor assumes normal settlement. Fair price rulings and partial fills can lose money.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 453 | 94 |
| Filled entries | 28 | 5 |
| Closed or matched | 28 | 5 |
| Still open | 0 | 0 |
| Event groups | 28 | 5 |
| Profitable fraction | 100.0% | 100.0% |
| Fees | $3.18 | $0.41 |
| Net on closed or matched positions | $1.52 | $0.14 |
| After outstanding principal at risk | $1.52 | $0.14 |
| After another 1¢ per contract | −$1.28 | −$0.36 |
| Realized drawdown | $0.00 | $0.00 |
| Peak committed | $123.50 | $19.88 |
| Dollar-hours | 299.79 | 25.62 |
| Return on peak capital | 1.2% | 0.7% |
| Annualized on deployed dollar-time | 4,443.0% | 4,865.1% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

| Opportunity | Development | Holdout |
|---|---:|---:|
| Pairs or baskets mapped | 283 | 158 |
| Simultaneously quoted | 248 | 150 |
| Gross episodes | 1586 | 873 |
| Positive after fees | 262 | 152 |
| Also five units deep | 453 | 94 |
| Survived 250 ms | 131 | 6 |
| Survived 1 s | 86 | 4 |
| Partial matches at 250 ms | 222 | 43 |
| Shared-leg conflicts | 103 | 1 |
| Mean gross duration, ms | 10460.57 | 3204.93 |
| Longest gross duration, ms | 341,678.61 | 117,753.10 |
| Maximum gross gap, ¢ | 20.000 | 25.000 |
| Maximum net gap at size, ¢ | 16.640 | 21.872 |
| Maximum bottleneck depth at net gap | 26,754.30 | 35,984.17 |

## What would change the verdict

Require complete synchronized fills across multiple independent events after costs.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

No matched entry in the new recording.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
