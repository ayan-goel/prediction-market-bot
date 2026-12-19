# Kalshi Favorite

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

A persistent calibration bias could remain after crossing the spread. Buy the favorite on Kalshi and hold to settlement. Use a 90¢ favorite threshold unless specified.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Only a verified binary resolution realizes P&L. Unresolved positions keep their collateral at risk.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 28,467 | 3,233 |
| Filled entries | 8,782 | 2,014 |
| Closed or matched | 1,647 | 1,256 |
| Still open | 7,135 | 758 |
| Event groups | 1,017 | 207 |
| Profitable fraction | 92.7% | 94.3% |
| Fees | $123.40 | $31.12 |
| Net on closed or matched positions | −$185.67 | −$59.94 |
| After outstanding principal at risk | −$34,521.17 | −$3,705.79 |
| After another 1¢ per contract | −$34,960.27 | −$3,806.49 |
| Realized drawdown | $198.15 | $108.26 |
| Peak committed | $34,396.61 | $6,734.28 |
| Dollar-hours | 177,266.21 | 12,329.48 |
| Return on peak capital | -0.5% | -0.9% |
| Annualized on deployed dollar-time | -917.6% | -4,258.5% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Require a new settlement cohort with different events and a positive result after the extra cost.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

675 entries, 147 closed or matched. Closed net was $4.65 including fees on closed positions. Total fees across all orders were $8.22. Hit rate was 95.9%, drawdown $10.00 and peak capital $2,693.92. After charging outstanding principal and 1¢ extra per unit, the result was −$2,586.29.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
