# Make Jump Fade

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

A resting order may improve the entry price after an overshoot. Fade a one-minute midpoint move of at least 5¢ with a resting order.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Fast reversals may leave the order unfilled.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 149,129 | 15,168 |
| Filled entries | 3,477 | 1,722 |
| Closed or matched | 3,273 | 1,705 |
| Still open | 204 | 17 |
| Event groups | 614 | 67 |
| Profitable fraction | 19.0% | 22.4% |
| Fees | $175.17 | $102.15 |
| Net on closed or matched positions | −$718.20 | −$319.83 |
| After outstanding principal at risk | −$764.46 | −$332.33 |
| After another 1¢ per contract | −$915.44 | −$401.01 |
| Realized drawdown | $720.69 | $319.83 |
| Peak committed | $106.13 | $100.79 |
| Dollar-hours | 240.20 | 94.87 |
| Return on peak capital | -676.7% | -317.3% |
| Annualized on deployed dollar-time | -2,619,284.6% | -2,953,108.9% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Compare realized fills with missed reversals after the same jumps.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

522 entries, 519 closed or matched. Closed net was −$83.96 including fees on closed positions. Total fees across all orders were $28.68. Hit rate was 26.6%, drawdown $85.46 and peak capital $26.04. After charging outstanding principal and 1¢ extra per unit, the result was −$113.25.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
