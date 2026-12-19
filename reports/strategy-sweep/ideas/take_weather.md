# Take Weather

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

The book may lag the NWS forecast. Cross when the estimated advantage over the touch exceeds 2¢ after entry fees. Seek an exit after five minutes.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. The reference is a model. A gap can reflect different settlement rules or stale inputs.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 84 | 53 |
| Filled entries | 57 | 45 |
| Closed or matched | 52 | 43 |
| Still open | 5 | 2 |
| Event groups | 1 | 1 |
| Profitable fraction | 0.0% | 0.0% |
| Fees | $1.83 | $1.62 |
| Net on closed or matched positions | −$4.30 | −$3.96 |
| After outstanding principal at risk | −$10.28 | −$9.67 |
| After another 1¢ per contract | −$13.13 | −$11.92 |
| Realized drawdown | $4.30 | $3.96 |
| Peak committed | $6.03 | $6.25 |
| Dollar-hours | 33.79 | 13.54 |
| Return on peak capital | -71.3% | -63.3% |
| Annualized on deployed dollar-time | -111,461.1% | -255,871.5% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Repeat with independently timestamped estimates and different events.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

55 entries, 54 closed or matched. Closed net was −$5.81 including fees on closed positions. Total fees across all orders were $2.82. Hit rate was 0.0%, drawdown $5.81 and peak capital $5.83. After charging outstanding principal and 1¢ extra per unit, the result was −$9.92.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
