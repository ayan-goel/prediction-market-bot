# Busy Jump Follow

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

Heavy trading may confirm a durable price change. Follow a one-minute midpoint move of at least 5¢ on at least 100 contracts that minute.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Volume can peak at the end of a move.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 9,933 | 4,563 |
| Filled entries | 8,143 | 3,453 |
| Closed or matched | 8,076 | 3,431 |
| Still open | 67 | 22 |
| Event groups | 856 | 113 |
| Profitable fraction | 17.0% | 17.5% |
| Fees | $970.46 | $435.81 |
| Net on closed or matched positions | −$2,787.40 | −$1,218.25 |
| After outstanding principal at risk | −$3,053.19 | −$1,300.04 |
| After another 1¢ per contract | −$3,460.34 | −$1,472.69 |
| Realized drawdown | $2,787.50 | $1,218.51 |
| Peak committed | $629.17 | $314.17 |
| Dollar-hours | 1,249.50 | 389.81 |
| Return on peak capital | -443.0% | -387.8% |
| Annualized on deployed dollar-time | -1,954,192.3% | -2,737,708.2% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Compare continuation against equally large moves with lower turnover.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

797 entries, 795 closed or matched. Closed net was −$216.21 including fees on closed positions. Total fees across all orders were $81.03. Hit rate was 28.7%, drawdown $216.21 and peak capital $62.89. After charging outstanding principal and 1¢ extra per unit, the result was −$264.00.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
