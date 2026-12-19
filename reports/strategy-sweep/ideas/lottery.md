# Lottery

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

A persistent calibration bias could remain after crossing the spread. Buy YES when YES is at most 10¢ and hold to settlement. Use a 90¢ favorite threshold unless specified.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Only a verified binary resolution realizes P&L. Unresolved positions keep their collateral at risk.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 29,777 | 2,032 |
| Filled entries | 13,353 | 1,705 |
| Closed or matched | 1,947 | 802 |
| Still open | 11,406 | 903 |
| Event groups | 2,195 | 368 |
| Profitable fraction | 6.4% | 6.6% |
| Fees | $259.91 | $35.28 |
| Net on closed or matched positions | −$217.39 | −$65.11 |
| After outstanding principal at risk | −$4,580.64 | −$375.14 |
| After another 1¢ per contract | −$5,248.29 | −$460.39 |
| Realized drawdown | $280.60 | $110.47 |
| Peak committed | $4,367.52 | $453.26 |
| Dollar-hours | 23,115.82 | 860.51 |
| Return on peak capital | -5.0% | -14.4% |
| Annualized on deployed dollar-time | -8,238.2% | -66,283.0% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Require a new settlement cohort with different events and a positive result after the extra cost.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

838 entries, 124 closed or matched. Closed net was −$29.44 including fees on closed positions. Total fees across all orders were $12.38. Hit rate was 1.6%, drawdown $29.44 and peak capital $221.21. After charging outstanding principal and 1¢ extra per unit, the result was −$291.71.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
