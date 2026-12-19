# Make Book

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

Joining the stronger side of a tight book may avoid paying the spread. Join the deeper side at a size ratio of at least four to one and a spread of at most 1¢.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. A long queue may fill only during a reversal.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 1,854,283 | 153,823 |
| Filled entries | 3,446 | 1,846 |
| Closed or matched | 3,200 | 1,822 |
| Still open | 246 | 24 |
| Event groups | 449 | 105 |
| Profitable fraction | 17.1% | 19.3% |
| Fees | $184.96 | $100.42 |
| Net on closed or matched positions | −$580.43 | −$284.11 |
| After outstanding principal at risk | −$636.10 | −$293.61 |
| After another 1¢ per contract | −$781.50 | −$364.17 |
| Realized drawdown | $580.47 | $284.11 |
| Peak committed | $165.85 | $79.91 |
| Dollar-hours | 327.01 | 91.15 |
| Return on peak capital | -350.0% | -355.5% |
| Annualized on deployed dollar-time | -1,554,865.8% | -2,730,421.0% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Compare filled orders with every signal and measure adverse moves after fills.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

633 entries, 627 closed or matched. Closed net was −$69.25 including fees on closed positions. Total fees across all orders were $30.26. Hit rate was 25.5%, drawdown $74.64 and peak capital $49.43. After charging outstanding principal and 1¢ extra per unit, the result was −$102.33.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
