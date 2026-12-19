# Poly Favorite

**Open exposure could erase the closed profit.**

## Hypothesis and test

A persistent calibration bias could remain after crossing the spread. Buy the favorite on Polymarket and hold to settlement. Use a 90¢ favorite threshold unless specified.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Only a verified binary resolution realizes P&L. Unresolved positions keep their collateral at risk.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 9,370 | 441 |
| Filled entries | 7,352 | 400 |
| Closed or matched | 1,352 | 2 |
| Still open | 6,000 | 398 |
| Event groups | 1,777 | 219 |
| Profitable fraction | 96.3% | 100.0% |
| Fees | $46.85 | $2.37 |
| Net on closed or matched positions | −$48.33 | $0.29 |
| After outstanding principal at risk | −$29,187.74 | −$1,929.27 |
| After another 1¢ per contract | −$29,555.34 | −$1,949.27 |
| Realized drawdown | $50.27 | $0.00 |
| Peak committed | $30,484.54 | $1,929.55 |
| Dollar-hours | 173,078.51 | 3,802.11 |
| Return on peak capital | -0.2% | 0.0% |
| Annualized on deployed dollar-time | -244.6% | 65.8% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Require a new settlement cohort with different events and a positive result after the extra cost.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

459 entries, 92 closed or matched. Closed net was $5.29 including fees on closed positions. Total fees across all orders were $2.70. Hit rate was 96.7%, drawdown $11.74 and peak capital $1,793.63. After charging outstanding principal and 1¢ extra per unit, the result was −$1,792.90.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
