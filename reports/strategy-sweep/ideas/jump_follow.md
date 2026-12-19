# Jump Follow

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

A large repricing may take more than a minute. Follow a one-minute midpoint move of at least 5¢.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. A single widening quote can move the midpoint.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 106,874 | 13,204 |
| Filled entries | 94,175 | 10,334 |
| Closed or matched | 91,072 | 10,205 |
| Still open | 3,103 | 129 |
| Event groups | 6,816 | 336 |
| Profitable fraction | 3.3% | 10.1% |
| Fees | $6,326.08 | $1,121.23 |
| Net on closed or matched positions | −$159,937.83 | −$8,120.26 |
| After outstanding principal at risk | −$172,708.75 | −$8,600.56 |
| After another 1¢ per contract | −$177,417.50 | −$9,117.26 |
| Realized drawdown | $159,937.83 | $8,120.68 |
| Peak committed | $15,032.28 | $1,040.56 |
| Dollar-hours | 45,969.91 | 1,643.63 |
| Return on peak capital | -1,064.0% | -780.4% |
| Annualized on deployed dollar-time | -3,047,766.1% | -4,327,833.2% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Repeat with both quotes moving in the same direction.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

3,878 entries, 3,789 closed or matched. Closed net was −$4,495.31 including fees on closed positions. Total fees across all orders were $256.35. Hit rate was 8.7%, drawdown $4,495.31 and peak capital $391.70. After charging outstanding principal and 1¢ extra per unit, the result was −$4,992.19.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
