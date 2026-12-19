# Favorite

**Open exposure could erase the closed profit.**

## Hypothesis and test

A persistent calibration bias could remain after crossing the spread. Buy YES at a midpoint of at least 90¢ and hold to settlement. Use a 90¢ favorite threshold unless specified.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Only a verified binary resolution realizes P&L. Unresolved positions keep their collateral at risk.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 7,159 | 1,204 |
| Filled entries | 2,926 | 762 |
| Closed or matched | 1,141 | 500 |
| Still open | 1,785 | 262 |
| Event groups | 1,201 | 188 |
| Profitable fraction | 95.8% | 95.2% |
| Fees | $40.15 | $11.90 |
| Net on closed or matched positions | $12.09 | $5.66 |
| After outstanding principal at risk | −$8,503.34 | −$1,252.24 |
| After another 1¢ per contract | −$8,649.64 | −$1,290.34 |
| Realized drawdown | $48.13 | $32.66 |
| Peak committed | $8,591.38 | $2,352.28 |
| Dollar-hours | 43,147.02 | 4,252.67 |
| Return on peak capital | 0.1% | 0.2% |
| Annualized on deployed dollar-time | 245.5% | 1,166.3% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Require a new settlement cohort with different events and a positive result after the extra cost.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

303 entries, 121 closed or matched. Closed net was −$6.38 including fees on closed positions. Total fees across all orders were $2.99. Hit rate was 94.2%, drawdown $14.12 and peak capital $942.88. After charging outstanding principal and 1¢ extra per unit, the result was −$902.24.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
