# Poly Jump Fade

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

Polymarket prices may rebound after an abrupt move. Fade a one-minute midpoint move of at least 5¢ on Polymarket only.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. A few fast markets could drive the result.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 63,295 | 2,165 |
| Filled entries | 62,128 | 2,124 |
| Closed or matched | 59,835 | 2,056 |
| Still open | 2,293 | 68 |
| Event groups | 6,323 | 262 |
| Profitable fraction | 1.9% | 1.4% |
| Fees | $2,629.49 | $126.44 |
| Net on closed or matched positions | −$108,257.73 | −$2,301.49 |
| After outstanding principal at risk | −$115,198.60 | −$2,489.40 |
| After another 1¢ per contract | −$118,305.00 | −$2,595.60 |
| Realized drawdown | $108,257.77 | $2,301.49 |
| Peak committed | $7,407.52 | $298.99 |
| Dollar-hours | 27,386.46 | 397.74 |
| Return on peak capital | -1,461.5% | -769.8% |
| Annualized on deployed dollar-time | -3,462,797.0% | -5,068,918.3% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Repeat after removing each dominant event in turn.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

3,312 entries, 3,229 closed or matched. Closed net was −$3,415.59 including fees on closed positions. Total fees across all orders were $178.66. Hit rate was 4.9%, drawdown $3,415.59 and peak capital $408.96. After charging outstanding principal and 1¢ extra per unit, the result was −$3,867.55.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
