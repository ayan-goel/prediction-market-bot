# Five Min Follow

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

A slow repricing may persist into the next minute. Follow a five-minute midpoint change of at least 3¢.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. A single jump could account for the entire move.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 241,418 | 31,158 |
| Filled entries | 218,686 | 25,829 |
| Closed or matched | 213,553 | 25,564 |
| Still open | 5,133 | 265 |
| Event groups | 8,840 | 568 |
| Profitable fraction | 2.5% | 8.2% |
| Fees | $14,684.10 | $2,537.33 |
| Net on closed or matched positions | −$311,811.13 | −$13,859.66 |
| After outstanding principal at risk | −$331,039.72 | −$14,807.17 |
| After another 1¢ per contract | −$341,974.02 | −$16,098.62 |
| Realized drawdown | $311,813.46 | $13,859.66 |
| Peak committed | $23,406.39 | $2,158.00 |
| Dollar-hours | 71,125.55 | 3,439.79 |
| Return on peak capital | -1,332.2% | -642.2% |
| Annualized on deployed dollar-time | -3,840,343.6% | -3,529,590.9% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Compare gradual paths with moves concentrated in the final minute.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

8,881 entries, 8,670 closed or matched. Closed net was −$7,963.07 including fees on closed positions. Total fees across all orders were $537.47. Hit rate was 4.8%, drawdown $7,963.07 and peak capital $873.59. After charging outstanding principal and 1¢ extra per unit, the result was −$9,117.49.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
