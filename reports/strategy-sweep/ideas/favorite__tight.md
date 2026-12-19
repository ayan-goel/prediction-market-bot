# Favorite  Tight

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

A persistent calibration bias could remain after crossing the spread. Buy YES at a midpoint of at least 90¢ and hold to settlement. Use a 90¢ favorite threshold unless specified. Also require a spread no wider than 1¢ and two-way prints.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Only a verified binary resolution realizes P&L. Unresolved positions keep their collateral at risk.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 605 | 331 |
| Filled entries | 530 | 281 |
| Closed or matched | 398 | 233 |
| Still open | 132 | 48 |
| Event groups | 261 | 59 |
| Profitable fraction | 95.5% | 92.3% |
| Fees | $7.57 | $4.89 |
| Net on closed or matched positions | $1.76 | −$31.35 |
| After outstanding principal at risk | −$625.78 | −$258.74 |
| After another 1¢ per contract | −$652.28 | −$272.79 |
| Realized drawdown | $28.13 | $42.57 |
| Peak committed | $666.57 | $653.07 |
| Dollar-hours | 2,157.21 | 969.29 |
| Return on peak capital | 0.3% | -4.8% |
| Annualized on deployed dollar-time | 713.6% | -28,335.7% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Require a new settlement cohort with different events and a positive result after the extra cost.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

104 entries, 83 closed or matched. Closed net was −$2.80 including fees on closed positions. Total fees across all orders were $1.23. Hit rate was 95.2%, drawdown $9.49 and peak capital $154.71. After charging outstanding principal and 1¢ extra per unit, the result was −$109.53.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
