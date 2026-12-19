# Poly Book

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

Polymarket depth may predict which side moves next. Buy YES when bid size is at least four times ask size and NO for the reverse on Polymarket only.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Listed markets and tick sizes differ across venues.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 1,259,243 | 84,879 |
| Filled entries | 1,168,176 | 81,558 |
| Closed or matched | 1,130,557 | 78,347 |
| Still open | 37,619 | 3,211 |
| Event groups | 24,158 | 1,887 |
| Profitable fraction | 0.2% | 0.1% |
| Fees | $36,039.72 | $3,617.24 |
| Net on closed or matched positions | −$861,728.75 | −$28,936.65 |
| After outstanding principal at risk | −$976,519.75 | −$39,154.12 |
| After another 1¢ per contract | −$1,034,928.55 | −$43,232.02 |
| Realized drawdown | $861,728.75 | $28,936.65 |
| Peak committed | $120,360.21 | $11,331.26 |
| Dollar-hours | 595,025.40 | 19,666.39 |
| Return on peak capital | -716.0% | -255.4% |
| Annualized on deployed dollar-time | -1,268,642.3% | -1,288,925.0% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Compare matched events with similar spreads on both venues.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)
