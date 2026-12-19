# Extreme Favorite  Deep

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

A persistent calibration bias could remain after crossing the spread. Buy YES at 95¢ or above and hold to settlement. Use a 90¢ favorite threshold unless specified. Also require at least 25 units at both touches.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Only a verified binary resolution realizes P&L. Unresolved positions keep their collateral at risk.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 1,345 | 535 |
| Filled entries | 1,326 | 529 |
| Closed or matched | 587 | 374 |
| Still open | 739 | 155 |
| Event groups | 533 | 126 |
| Profitable fraction | 99.1% | 96.8% |
| Fees | $9.52 | $4.40 |
| Net on closed or matched positions | $41.86 | −$14.10 |
| After outstanding principal at risk | −$3,572.94 | −$772.69 |
| After another 1¢ per contract | −$3,639.24 | −$799.14 |
| Realized drawdown | $9.53 | $27.23 |
| Peak committed | $3,658.58 | $1,641.34 |
| Dollar-hours | 15,431.53 | 2,706.27 |
| Return on peak capital | 1.1% | -0.9% |
| Annualized on deployed dollar-time | 2,376.4% | -4,564.5% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Require a new settlement cohort with different events and a positive result after the extra cost.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

187 entries, 83 closed or matched. Closed net was −$1.22 including fees on closed positions. Total fees across all orders were $1.03. Hit rate was 97.6%, drawdown $4.90 and peak capital $554.33. After charging outstanding principal and 1¢ extra per unit, the result was −$520.94.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
