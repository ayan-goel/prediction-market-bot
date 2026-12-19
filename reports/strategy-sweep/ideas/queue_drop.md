# Queue Drop

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

A depleted queue may soon lose its price level. Buy YES for an ask size drop of at least 75% in one minute at the same price, NO for a bid drop. Skip simultaneous drops.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Cancellations and intervening quote changes can mimic trades.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 101,819 | 13,526 |
| Filled entries | 82,507 | 10,333 |
| Closed or matched | 79,872 | 10,117 |
| Still open | 2,635 | 216 |
| Event groups | 8,687 | 1,198 |
| Profitable fraction | 1.0% | 3.6% |
| Fees | $6,243.91 | $693.92 |
| Net on closed or matched positions | −$40,514.53 | −$3,052.29 |
| After outstanding principal at risk | −$47,188.07 | −$3,730.35 |
| After another 1¢ per contract | −$51,313.42 | −$4,247.00 |
| Realized drawdown | $40,514.53 | $3,052.76 |
| Peak committed | $7,530.46 | $970.50 |
| Dollar-hours | 25,098.13 | 1,564.84 |
| Return on peak capital | -538.0% | -314.5% |
| Annualized on deployed dollar-time | -1,414,078.6% | -1,708,676.0% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Verify that prints consumed size while the level stayed in place.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

8,479 entries, 8,309 closed or matched. Closed net was −$2,860.90 including fees on closed positions. Total fees across all orders were $517.17. Hit rate was 0.5%, drawdown $2,860.90 and peak capital $830.12. After charging outstanding principal and 1¢ extra per unit, the result was −$3,779.75.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
