# Jump Fade

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

A sudden move can overshoot as liquidity disappears. Fade a one-minute midpoint move of at least 5¢.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Fresh news can make a jump permanent.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 104,213 | 12,807 |
| Filled entries | 95,527 | 10,893 |
| Closed or matched | 92,266 | 10,773 |
| Still open | 3,261 | 120 |
| Event groups | 6,816 | 335 |
| Profitable fraction | 3.0% | 9.8% |
| Fees | $6,674.75 | $1,184.93 |
| Net on closed or matched positions | −$131,334.52 | −$6,882.41 |
| After outstanding principal at risk | −$140,966.13 | −$7,191.44 |
| After another 1¢ per contract | −$145,742.48 | −$7,736.09 |
| Realized drawdown | $131,334.57 | $6,882.41 |
| Peak committed | $11,622.84 | $943.39 |
| Dollar-hours | 33,923.35 | 1,279.23 |
| Return on peak capital | -1,130.0% | -729.5% |
| Annualized on deployed dollar-time | -3,391,441.0% | -4,712,974.5% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Check whether both executable prices recover after the jump.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

3,960 entries, 3,873 closed or matched. Closed net was −$3,533.69 including fees on closed positions. Total fees across all orders were $254.17. Hit rate was 8.1%, drawdown $3,533.69 and peak capital $427.00. After charging outstanding principal and 1¢ extra per unit, the result was −$4,028.74.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
