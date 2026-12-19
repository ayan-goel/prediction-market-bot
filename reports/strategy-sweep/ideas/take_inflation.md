# Take Inflation

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

The book may lag the Cleveland Fed nowcast. Cross when the estimated advantage over the touch exceeds 2¢ after entry fees. Seek an exit after five minutes.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. The reference is a model. A gap can reflect different settlement rules or stale inputs.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 70 | 79 |
| Filled entries | 60 | 32 |
| Closed or matched | 55 | 29 |
| Still open | 5 | 3 |
| Event groups | 1 | 1 |
| Profitable fraction | 0.0% | 0.0% |
| Fees | $8.66 | $3.04 |
| Net on closed or matched positions | −$13.35 | −$5.81 |
| After outstanding principal at risk | −$21.91 | −$10.84 |
| After another 1¢ per contract | −$24.91 | −$12.44 |
| Realized drawdown | $13.35 | $5.81 |
| Peak committed | $8.56 | $8.56 |
| Dollar-hours | 43.44 | 14.36 |
| Return on peak capital | -156.0% | -68.0% |
| Annualized on deployed dollar-time | -269,212.1% | -354,739.6% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Repeat with independently timestamped estimates and different events.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

37 entries, 34 closed or matched. Closed net was −$5.42 including fees on closed positions. Total fees across all orders were $3.19. Hit rate was 0.0%, drawdown $5.42 and peak capital $8.56. After charging outstanding principal and 1¢ extra per unit, the result was −$12.29.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
