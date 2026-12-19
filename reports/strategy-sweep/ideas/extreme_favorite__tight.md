# Extreme Favorite  Tight

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

A persistent calibration bias could remain after crossing the spread. Buy YES at 95¢ or above and hold to settlement. Use a 90¢ favorite threshold unless specified. Also require a spread no wider than 1¢ and two-way prints.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Only a verified binary resolution realizes P&L. Unresolved positions keep their collateral at risk.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 401 | 226 |
| Filled entries | 364 | 200 |
| Closed or matched | 285 | 169 |
| Still open | 79 | 31 |
| Event groups | 201 | 47 |
| Profitable fraction | 99.3% | 94.7% |
| Fees | $2.53 | $1.77 |
| Net on closed or matched positions | $21.14 | −$24.26 |
| After outstanding principal at risk | −$365.00 | −$175.68 |
| After another 1¢ per contract | −$383.20 | −$185.68 |
| Realized drawdown | $9.67 | $29.53 |
| Peak committed | $415.50 | $444.17 |
| Dollar-hours | 1,390.56 | 647.11 |
| Return on peak capital | 5.1% | -5.5% |
| Annualized on deployed dollar-time | 13,316.0% | -32,847.6% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Require a new settlement cohort with different events and a positive result after the extra cost.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

87 entries, 71 closed or matched. Closed net was −$8.65 including fees on closed positions. Total fees across all orders were $0.49. Hit rate was 95.8%, drawdown $10.19 and peak capital $127.91. After charging outstanding principal and 1¢ extra per unit, the result was −$91.64.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
