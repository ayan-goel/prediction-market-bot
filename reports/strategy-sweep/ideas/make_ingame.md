# Make Ingame

**Diagnostic with assumed timestamps. Closed trades did not cover costs on holdout.**

## Hypothesis and test

The book may lag the reconstructed score and clock model. Join when the estimated advantage over the touch exceeds 2¢ after entry fees. Seek an exit after five minutes.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. The [score model](../../../docs/ingame.md) uses reconstructed play times. The reference is a model. A gap can reflect different settlement rules or stale inputs.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 1,477 | 1,115 |
| Filled entries | 261 | 244 |
| Closed or matched | 244 | 238 |
| Still open | 17 | 6 |
| Event groups | 38 | 32 |
| Profitable fraction | 26.6% | 33.6% |
| Fees | $17.95 | $16.93 |
| Net on closed or matched positions | −$35.98 | −$29.56 |
| After outstanding principal at risk | −$37.66 | −$30.34 |
| After another 1¢ per contract | −$49.24 | −$41.94 |
| Realized drawdown | $36.38 | $32.25 |
| Peak committed | $39.53 | $45.34 |
| Dollar-hours | 36.93 | 42.38 |
| Return on peak capital | -91.0% | -65.2% |
| Annualized on deployed dollar-time | -853,515.4% | -610,905.7% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Repeat with independently timestamped estimates and different events.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)
