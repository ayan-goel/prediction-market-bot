# Short Longshot

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

A persistent calibration bias could remain after crossing the spread. Buy NO at a YES midpoint of at most 10¢ and hold to settlement. Use a 90¢ favorite threshold unless specified.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Only a verified binary resolution realizes P&L. Unresolved positions keep their collateral at risk.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 30,783 | 2,530 |
| Filled entries | 13,285 | 1,685 |
| Closed or matched | 1,922 | 788 |
| Still open | 11,363 | 897 |
| Event groups | 2,173 | 365 |
| Profitable fraction | 93.5% | 93.8% |
| Fees | $131.23 | $21.98 |
| Net on closed or matched positions | −$246.79 | −$65.23 |
| After outstanding principal at risk | −$55,267.83 | −$4,397.36 |
| After another 1¢ per contract | −$55,932.08 | −$4,481.61 |
| Realized drawdown | $250.66 | $100.85 |
| Peak committed | $55,073.08 | $6,079.51 |
| Dollar-hours | 307,372.17 | 11,930.04 |
| Return on peak capital | -0.4% | -1.1% |
| Annualized on deployed dollar-time | -703.4% | -4,789.6% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Require a new settlement cohort with different events and a positive result after the extra cost.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

834 entries, 119 closed or matched. Closed net was $16.75 including fees on closed positions. Total fees across all orders were $7.95. Hit rate was 98.3%, drawdown $4.72 and peak capital $3,495.88. After charging outstanding principal and 1¢ extra per unit, the result was −$3,486.39.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
