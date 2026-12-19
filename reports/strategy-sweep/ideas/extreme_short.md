# Extreme Short

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

A persistent calibration bias could remain after crossing the spread. Buy NO when YES is at most 5¢ and hold to settlement. Use a 90¢ favorite threshold unless specified.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Only a verified binary resolution realizes P&L. Unresolved positions keep their collateral at risk.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 19,088 | 1,905 |
| Filled entries | 8,098 | 1,275 |
| Closed or matched | 1,436 | 676 |
| Still open | 6,662 | 599 |
| Event groups | 1,654 | 270 |
| Profitable fraction | 96.5% | 96.7% |
| Fees | $43.45 | $9.24 |
| Net on closed or matched positions | −$102.43 | −$30.23 |
| After outstanding principal at risk | −$32,872.81 | −$2,973.43 |
| After another 1¢ per contract | −$33,277.71 | −$3,037.18 |
| Realized drawdown | $106.39 | $51.82 |
| Peak committed | $32,794.81 | $4,380.70 |
| Dollar-hours | 178,638.58 | 8,282.41 |
| Return on peak capital | -0.3% | -0.7% |
| Annualized on deployed dollar-time | -502.3% | -3,197.7% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Require a new settlement cohort with different events and a positive result after the extra cost.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

548 entries, 99 closed or matched. Closed net was $10.38 including fees on closed positions. Total fees across all orders were $2.77. Hit rate was 100.0%, drawdown $0.00 and peak capital $2,274.92. After charging outstanding principal and 1¢ extra per unit, the result was −$2,227.83.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
