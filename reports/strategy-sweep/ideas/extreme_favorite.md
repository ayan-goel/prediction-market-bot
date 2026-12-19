# Extreme Favorite

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

A persistent calibration bias could remain after crossing the spread. Buy YES at 95¢ or above and hold to settlement. Use a 90¢ favorite threshold unless specified.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Only a verified binary resolution realizes P&L. Unresolved positions keep their collateral at risk.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 3,277 | 923 |
| Filled entries | 1,697 | 578 |
| Closed or matched | 838 | 411 |
| Still open | 859 | 167 |
| Event groups | 766 | 132 |
| Profitable fraction | 98.7% | 96.8% |
| Fees | $11.38 | $4.77 |
| Net on closed or matched positions | $33.34 | −$14.96 |
| After outstanding principal at risk | −$4,168.14 | −$832.22 |
| After another 1¢ per contract | −$4,252.99 | −$861.12 |
| Realized drawdown | $22.15 | $25.32 |
| Peak committed | $4,245.25 | $1,724.36 |
| Dollar-hours | 19,695.73 | 2,898.52 |
| Return on peak capital | 0.8% | -0.9% |
| Annualized on deployed dollar-time | 1,483.1% | -4,519.8% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Require a new settlement cohort with different events and a positive result after the extra cost.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

224 entries, 110 closed or matched. Closed net was −$7.50 including fees on closed positions. Total fees across all orders were $1.19. Hit rate was 96.4%, drawdown $11.96 and peak capital $632.14. After charging outstanding principal and 1¢ extra per unit, the result was −$578.14.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
