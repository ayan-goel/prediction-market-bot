# Flow Evening

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

Evening traders may respond gradually to new information. Follow the side with at least 80% of volume when 25 or more contracts trade in a minute from 6 pm until midnight Eastern.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Live sports schedules can concentrate evening trades.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 43,527 | 23,733 |
| Filled entries | 40,590 | 21,371 |
| Closed or matched | 39,539 | 21,123 |
| Still open | 1,051 | 248 |
| Event groups | 2,018 | 859 |
| Profitable fraction | 4.0% | 7.1% |
| Fees | $4,883.42 | $2,202.47 |
| Net on closed or matched positions | −$9,554.42 | −$4,754.37 |
| After outstanding principal at risk | −$11,939.84 | −$5,344.19 |
| After another 1¢ per contract | −$13,969.34 | −$6,412.74 |
| Realized drawdown | $9,567.67 | $4,754.37 |
| Peak committed | $3,211.12 | $1,200.66 |
| Dollar-hours | 4,908.30 | 2,090.40 |
| Return on peak capital | -297.5% | -396.0% |
| Annualized on deployed dollar-time | -1,705,209.7% | -1,992,354.2% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Compare sports and other markets across independent evenings.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

1,831 entries, 1,799 closed or matched. Closed net was −$329.98 including fees on closed positions. Total fees across all orders were $192.95. Hit rate was 3.3%, drawdown $329.98 and peak capital $331.44. After charging outstanding principal and 1¢ extra per unit, the result was −$468.03.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
