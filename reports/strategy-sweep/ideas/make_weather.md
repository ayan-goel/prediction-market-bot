# Make Weather

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

The book may lag the NWS forecast. Join when the estimated advantage over the touch exceeds 2¢ after entry fees. Seek an exit after five minutes.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. The reference is a model. A gap can reflect different settlement rules or stale inputs.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 712 | 406 |
| Filled entries | 2 | 4 |
| Closed or matched | 0 | 3 |
| Still open | 2 | 1 |
| Event groups | 1 | 1 |
| Profitable fraction | — | 0.0% |
| Fees | $0.00 | $0.22 |
| Net on closed or matched positions | $0.00 | −$0.32 |
| After outstanding principal at risk | −$5.25 | −$3.42 |
| After another 1¢ per contract | −$5.35 | −$3.59 |
| Realized drawdown | $0.00 | $0.32 |
| Peak committed | $5.25 | $5.35 |
| Dollar-hours | 26.76 | 3.69 |
| Return on peak capital | 0.0% | -5.9% |
| Annualized on deployed dollar-time | 0.0% | -75,376.4% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Repeat with independently timestamped estimates and different events.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

5 entries, 4 closed or matched. Closed net was −$0.42 including fees on closed positions. Total fees across all orders were $0.19. Hit rate was 0.0%, drawdown $0.42 and peak capital $1.50. After charging outstanding principal and 1¢ extra per unit, the result was −$0.79.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
