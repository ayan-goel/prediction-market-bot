# Flow Follow

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

Aggressive traders may split an order over several minutes. Follow the side with at least 80% of volume when 25 or more contracts trade in a minute.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. One large trade can dominate the minute.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 84,456 | 23,733 |
| Filled entries | 78,938 | 21,371 |
| Closed or matched | 77,204 | 21,123 |
| Still open | 1,734 | 248 |
| Event groups | 3,673 | 859 |
| Profitable fraction | 4.2% | 7.1% |
| Fees | $8,998.59 | $2,202.47 |
| Net on closed or matched positions | −$17,787.34 | −$4,754.37 |
| After outstanding principal at risk | −$21,776.14 | −$5,344.19 |
| After another 1¢ per contract | −$25,723.04 | −$6,412.74 |
| Realized drawdown | $17,800.59 | $4,754.37 |
| Peak committed | $4,791.55 | $1,200.66 |
| Dollar-hours | 15,621.30 | 2,090.40 |
| Return on peak capital | -371.2% | -396.0% |
| Annualized on deployed dollar-time | -997,465.5% | -1,992,354.2% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Repeat with a minimum count of distinct prints.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

10,961 entries, 10,772 closed or matched. Closed net was −$1,936.76 including fees on closed positions. Total fees across all orders were $1,084.38. Hit rate was 3.0%, drawdown $1,936.76 and peak capital $538.05. After charging outstanding principal and 1¢ extra per unit, the result was −$2,836.23.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
