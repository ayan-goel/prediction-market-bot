# Flow Overnight

**No qualifying holdout fill.**

## Hypothesis and test

Overnight liquidity may adjust slowly to aggressive trades. Follow the side with at least 80% of volume when 25 or more contracts trade in a minute from midnight until 6 am Eastern.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Wide overnight spreads can erase continuation gains.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 0 | 0 |
| Filled entries | 0 | 0 |
| Closed or matched | 0 | 0 |
| Still open | 0 | 0 |
| Event groups | 0 | 0 |
| Profitable fraction | — | — |
| Fees | $0.00 | $0.00 |
| Net on closed or matched positions | $0.00 | $0.00 |
| After outstanding principal at risk | $0.00 | $0.00 |
| After another 1¢ per contract | $0.00 | $0.00 |
| Realized drawdown | $0.00 | $0.00 |
| Peak committed | $0.00 | $0.00 |
| Dollar-hours | 0.00 | 0.00 |
| Return on peak capital | — | — |
| Annualized on deployed dollar-time | — | — |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Compare against daytime observations at similar spreads.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

9,246 entries, 9,079 closed or matched. Closed net was −$1,627.03 including fees on closed positions. Total fees across all orders were $899.90. Hit rate was 2.9%, drawdown $1,627.03 and peak capital $508.93. After charging outstanding principal and 1¢ extra per unit, the result was −$2,420.74.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
