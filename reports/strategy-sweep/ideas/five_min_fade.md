# Five Min Fade

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

Large five-minute moves may reflect temporary overshooting. Fade a five-minute midpoint change of at least 10¢.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. The endpoints can straddle a genuine change in the event.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 88,715 | 11,283 |
| Filled entries | 80,812 | 9,549 |
| Closed or matched | 78,651 | 9,458 |
| Still open | 2,161 | 91 |
| Event groups | 5,015 | 222 |
| Profitable fraction | 3.0% | 8.6% |
| Fees | $5,463.27 | $1,055.03 |
| Net on closed or matched positions | −$100,397.77 | −$5,458.84 |
| After outstanding principal at risk | −$106,509.00 | −$5,661.44 |
| After another 1¢ per contract | −$110,549.60 | −$6,138.89 |
| Realized drawdown | $100,401.69 | $5,458.84 |
| Peak committed | $7,637.54 | $688.21 |
| Dollar-hours | 18,799.49 | 864.58 |
| Return on peak capital | -1,314.5% | -793.2% |
| Annualized on deployed dollar-time | -4,678,235.5% | -5,530,964.0% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Check whether reversals persist outside scheduled news windows.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

2,730 entries, 2,680 closed or matched. Closed net was −$2,194.72 including fees on closed positions. Total fees across all orders were $160.01. Hit rate was 7.9%, drawdown $2,194.72 and peak capital $202.36. After charging outstanding principal and 1¢ extra per unit, the result was −$2,483.84.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
