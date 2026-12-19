# Make Before Last Hour

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

Earlier quotes may avoid the risk of final repricing. Join the deeper side at a size ratio of at least four to one and a spread of at most 1¢ with more than one hour left to listed expiry.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. The event can resolve ahead of schedule.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 1,830,210 | 147,034 |
| Filled entries | 2,909 | 1,191 |
| Closed or matched | 2,665 | 1,171 |
| Still open | 244 | 20 |
| Event groups | 273 | 101 |
| Profitable fraction | 14.8% | 15.8% |
| Fees | $163.45 | $64.43 |
| Net on closed or matched positions | −$461.19 | −$178.96 |
| After outstanding principal at risk | −$512.77 | −$188.44 |
| After another 1¢ per contract | −$632.80 | −$232.44 |
| Realized drawdown | $461.19 | $178.96 |
| Peak committed | $154.02 | $66.86 |
| Dollar-hours | 290.96 | 56.13 |
| Return on peak capital | -299.4% | -267.7% |
| Annualized on deployed dollar-time | -1,388,507.3% | -2,793,120.0% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Match earlier quotes to last-hour quotes by event and price.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

319 entries, 314 closed or matched. Closed net was −$41.54 including fees on closed positions. Total fees across all orders were $15.12. Hit rate was 14.3%, drawdown $41.54 and peak capital $28.95. After charging outstanding principal and 1¢ extra per unit, the result was −$58.79.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
