# Thin Jump Fade

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

A shallow book may amplify temporary moves. Fade a one-minute midpoint move of at least 5¢ when either touch has fewer than 25 contracts.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. The thin side may also block an exit.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 69,676 | 7,164 |
| Filled entries | 61,015 | 5,225 |
| Closed or matched | 58,574 | 5,152 |
| Still open | 2,441 | 73 |
| Event groups | 5,666 | 285 |
| Profitable fraction | 2.8% | 9.9% |
| Fees | $3,696.68 | $550.65 |
| Net on closed or matched positions | −$89,800.34 | −$3,884.28 |
| After outstanding principal at risk | −$96,900.99 | −$4,069.53 |
| After another 1¢ per contract | −$99,951.74 | −$4,330.78 |
| Realized drawdown | $89,802.17 | $3,884.28 |
| Peak committed | $8,360.51 | $598.64 |
| Dollar-hours | 24,546.34 | 832.52 |
| Return on peak capital | -1,074.1% | -648.9% |
| Annualized on deployed dollar-time | -3,204,758.9% | -4,087,146.6% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Compare recovery and failed exits against jumps in deeper books.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

2,358 entries, 2,308 closed or matched. Closed net was −$2,104.45 including fees on closed positions. Total fees across all orders were $135.83. Hit rate was 7.0%, drawdown $2,104.45 and peak capital $275.54. After charging outstanding principal and 1¢ extra per unit, the result was −$2,386.28.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
