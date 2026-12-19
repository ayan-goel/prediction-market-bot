# Make Flow Fade

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

Providing liquidity against one-sided flow may earn a better reversal price. Join against at least 80% one-way flow on at least 25 contracts in the last minute.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Continued selling or buying can overwhelm the resting order.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 109,974 | 29,021 |
| Filled entries | 7,190 | 3,087 |
| Closed or matched | 6,947 | 3,052 |
| Still open | 243 | 35 |
| Event groups | 752 | 145 |
| Profitable fraction | 17.0% | 17.3% |
| Fees | $401.32 | $185.66 |
| Net on closed or matched positions | −$1,155.77 | −$501.41 |
| After outstanding principal at risk | −$1,273.16 | −$523.96 |
| After another 1¢ per contract | −$1,602.75 | −$659.32 |
| Realized drawdown | $1,155.77 | $501.41 |
| Peak committed | $290.68 | $139.40 |
| Dollar-hours | 652.50 | 178.06 |
| Return on peak capital | -397.6% | -359.7% |
| Annualized on deployed dollar-time | -1,551,650.9% | -2,466,722.0% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Compare passive and aggressive fades at the same decisions.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

810 entries, 791 closed or matched. Closed net was −$137.34 including fees on closed positions. Total fees across all orders were $40.33. Hit rate was 18.3%, drawdown $137.34 and peak capital $44.13. After charging outstanding principal and 1¢ extra per unit, the result was −$197.57.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
