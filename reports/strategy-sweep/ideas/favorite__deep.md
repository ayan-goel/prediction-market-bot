# Favorite  Deep

**Open exposure could erase the closed profit.**

## Hypothesis and test

A persistent calibration bias could remain after crossing the spread. Buy YES at a midpoint of at least 90¢ and hold to settlement. Use a 90¢ favorite threshold unless specified. Also require at least 25 units at both touches.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Only a verified binary resolution realizes P&L. Unresolved positions keep their collateral at risk.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 2,396 | 698 |
| Filled entries | 2,368 | 686 |
| Closed or matched | 845 | 453 |
| Still open | 1,523 | 233 |
| Event groups | 898 | 175 |
| Profitable fraction | 96.0% | 95.1% |
| Fees | $34.36 | $10.72 |
| Net on closed or matched positions | $26.87 | $3.98 |
| After outstanding principal at risk | −$7,235.41 | −$1,115.75 |
| After another 1¢ per contract | −$7,353.81 | −$1,150.05 |
| Realized drawdown | $31.85 | $32.71 |
| Peak committed | $7,329.17 | $2,192.65 |
| Dollar-hours | 34,482.44 | 3,833.19 |
| Return on peak capital | 0.4% | 0.2% |
| Annualized on deployed dollar-time | 682.7% | 909.4% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Require a new settlement cohort with different events and a positive result after the extra cost.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

263 entries, 97 closed or matched. Closed net was −$4.08 including fees on closed positions. Total fees across all orders were $2.50. Hit rate was 94.8%, drawdown $11.81 and peak capital $847.48. After charging outstanding principal and 1¢ extra per unit, the result was −$821.52.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
