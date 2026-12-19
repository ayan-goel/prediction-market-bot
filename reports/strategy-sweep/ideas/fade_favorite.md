# Fade Favorite

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

A persistent calibration bias could remain after crossing the spread. Buy NO when YES is at least 90¢ and hold to settlement. Use a 90¢ favorite threshold unless specified.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Only a verified binary resolution realizes P&L. Unresolved positions keep their collateral at risk.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 5,261 | 960 |
| Filled entries | 2,950 | 752 |
| Closed or matched | 1,154 | 493 |
| Still open | 1,796 | 259 |
| Event groups | 1,220 | 189 |
| Profitable fraction | 4.3% | 4.7% |
| Fees | $68.15 | $17.76 |
| Net on closed or matched positions | −$241.81 | −$96.68 |
| After outstanding principal at risk | −$1,067.35 | −$200.82 |
| After another 1¢ per contract | −$1,214.85 | −$238.42 |
| Realized drawdown | $256.32 | $103.54 |
| Peak committed | $832.35 | $199.61 |
| Dollar-hours | 3,876.58 | 354.04 |
| Return on peak capital | -29.1% | -48.4% |
| Annualized on deployed dollar-time | -54,642.9% | -239,212.3% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Require a new settlement cohort with different events and a positive result after the extra cost.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

303 entries, 119 closed or matched. Closed net was −$8.01 including fees on closed positions. Total fees across all orders were $4.65. Hit rate was 5.0%, drawdown $16.43 and peak capital $71.94. After charging outstanding principal and 1¢ extra per unit, the result was −$92.01.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
