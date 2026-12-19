# Last Hour

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

A persistent calibration bias could remain after crossing the spread. Buy either favorite with at most an hour remaining and hold to settlement. Use a 90¢ favorite threshold unless specified.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Only a verified binary resolution realizes P&L. Unresolved positions keep their collateral at risk.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 3,263 | 1,485 |
| Filled entries | 2,445 | 923 |
| Closed or matched | 1,690 | 762 |
| Still open | 755 | 161 |
| Event groups | 1,100 | 57 |
| Profitable fraction | 94.9% | 94.8% |
| Fees | $16.99 | $12.90 |
| Net on closed or matched positions | −$164.22 | −$43.86 |
| After outstanding principal at risk | −$3,807.76 | −$818.84 |
| After another 1¢ per contract | −$3,930.01 | −$864.99 |
| Realized drawdown | $166.46 | $65.74 |
| Peak committed | $4,050.40 | $2,107.94 |
| Dollar-hours | 17,966.90 | 2,554.90 |
| Return on peak capital | -4.1% | -2.1% |
| Annualized on deployed dollar-time | -8,006.7% | -15,039.9% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Require a new settlement cohort with different events and a positive result after the extra cost.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

203 entries, 188 closed or matched. Closed net was $4.08 including fees on closed positions. Total fees across all orders were $1.85. Hit rate was 96.3%, drawdown $16.31 and peak capital $246.89. After charging outstanding principal and 1¢ extra per unit, the result was −$79.24.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
