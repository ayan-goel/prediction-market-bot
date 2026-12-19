# Earlier

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

A persistent calibration bias could remain after crossing the spread. Buy either favorite with more than an hour remaining and hold to settlement. Use a 90¢ favorite threshold unless specified.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Only a verified binary resolution realizes P&L. Unresolved positions keep their collateral at risk.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 36,148 | 3,088 |
| Filled entries | 14,979 | 2,030 |
| Closed or matched | 1,896 | 932 |
| Still open | 13,083 | 1,098 |
| Event groups | 2,112 | 424 |
| Profitable fraction | 94.5% | 94.4% |
| Fees | $162.66 | $27.05 |
| Net on closed or matched positions | −$122.71 | −$39.13 |
| After outstanding principal at risk | −$63,348.23 | −$5,337.50 |
| After another 1¢ per contract | −$64,097.18 | −$5,439.00 |
| Realized drawdown | $144.29 | $55.23 |
| Peak committed | $63,301.03 | $7,902.15 |
| Dollar-hours | 344,927.73 | 15,244.02 |
| Return on peak capital | -0.2% | -0.5% |
| Annualized on deployed dollar-time | -311.6% | -2,248.5% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Require a new settlement cohort with different events and a positive result after the extra cost.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

951 entries, 70 closed or matched. Closed net was $9.19 including fees on closed positions. Total fees across all orders were $9.31. Hit rate was 97.1%, drawdown $9.16 and peak capital $4,278.05. After charging outstanding principal and 1¢ extra per unit, the result was −$4,302.40.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
