# Make Last Hour

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

Near expiry a tight book may attract enough trades to reach a resting order. Join the deeper side at a size ratio of at least four to one and a spread of at most 1¢ in the final hour before listed expiry.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Listed expiry may differ from the last trade or settlement.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 23,004 | 8,162 |
| Filled entries | 578 | 878 |
| Closed or matched | 576 | 874 |
| Still open | 2 | 4 |
| Event groups | 200 | 33 |
| Profitable fraction | 29.0% | 25.6% |
| Fees | $24.23 | $45.93 |
| Net on closed or matched positions | −$124.51 | −$137.75 |
| After outstanding principal at risk | −$128.60 | −$137.76 |
| After another 1¢ per contract | −$155.66 | −$171.74 |
| Realized drawdown | $124.55 | $137.75 |
| Peak committed | $38.30 | $87.81 |
| Dollar-hours | 47.45 | 49.54 |
| Return on peak capital | -325.1% | -156.9% |
| Annualized on deployed dollar-time | -2,298,895.7% | -2,435,854.3% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Compare failed exits and verified payouts with earlier quotes.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

317 entries, 316 closed or matched. Closed net was −$26.42 including fees on closed positions. Total fees across all orders were $15.40. Hit rate was 37.0%, drawdown $37.55 and peak capital $22.72. After charging outstanding principal and 1¢ extra per unit, the result was −$42.39.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
