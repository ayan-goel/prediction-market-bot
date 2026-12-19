# Make Sports

**No closed holdout trade. All filled exposure remains open.**

## Hypothesis and test

The book may lag the pregame sportsbook consensus. Join when the estimated advantage over the touch exceeds 2¢ after entry fees. Seek an exit after five minutes.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. The reference is a model. A gap can reflect different settlement rules or stale inputs.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 2,480 | 5,302 |
| Filled entries | 22 | 1 |
| Closed or matched | 22 | 0 |
| Still open | 0 | 1 |
| Event groups | 6 | 1 |
| Profitable fraction | 0.0% | — |
| Fees | $1.96 | $0.02 |
| Net on closed or matched positions | −$2.99 | $0.00 |
| After outstanding principal at risk | −$2.99 | −$2.22 |
| After another 1¢ per contract | −$4.07 | −$2.27 |
| Realized drawdown | $2.99 | $0.00 |
| Peak committed | $8.81 | $2.22 |
| Dollar-hours | 3.92 | 1.96 |
| Return on peak capital | -34.0% | 0.0% |
| Annualized on deployed dollar-time | -670,041.8% | 0.0% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Repeat with independently timestamped estimates and different events.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

6 entries, 6 closed or matched. Closed net was −$0.97 including fees on closed positions. Total fees across all orders were $0.62. Hit rate was 0.0%, drawdown $0.97 and peak capital $2.37. After charging outstanding principal and 1¢ extra per unit, the result was −$1.27.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
