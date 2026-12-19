# Flow Fade

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

One-sided demand may move prices temporarily. Fade the side with at least 80% of volume when 25 or more contracts trade in a minute.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Informed traders can sustain one-sided demand.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 88,241 | 24,175 |
| Filled entries | 80,824 | 21,437 |
| Closed or matched | 79,522 | 21,204 |
| Still open | 1,302 | 233 |
| Event groups | 3,666 | 871 |
| Profitable fraction | 3.7% | 6.1% |
| Fees | $9,280.77 | $2,230.54 |
| Net on closed or matched positions | −$18,923.49 | −$4,940.91 |
| After outstanding principal at risk | −$22,703.72 | −$5,589.41 |
| After another 1¢ per contract | −$26,744.92 | −$6,661.26 |
| Realized drawdown | $18,923.49 | $4,940.91 |
| Peak committed | $4,789.31 | $1,077.86 |
| Dollar-hours | 16,209.72 | 2,029.42 |
| Return on peak capital | -395.1% | -458.4% |
| Annualized on deployed dollar-time | -1,022,656.5% | -2,132,750.3% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Check whether prices recover when the dominant flow stops.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

11,010 entries, 10,831 closed or matched. Closed net was −$2,002.96 including fees on closed positions. Total fees across all orders were $1,100.87. Hit rate was 2.5%, drawdown $2,002.96 and peak capital $724.13. After charging outstanding principal and 1¢ extra per unit, the result was −$3,129.25.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
