# Absorption

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

One-sided trades with little price impact may face strong opposing liquidity. Fade at least 80% one-way flow on 25 or more contracts if the minute move is under 1¢.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Midpoint stability does not establish that liquidity replenished.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 50,107 | 12,169 |
| Filled entries | 47,327 | 11,405 |
| Closed or matched | 46,877 | 11,305 |
| Still open | 450 | 100 |
| Event groups | 2,058 | 646 |
| Profitable fraction | 1.5% | 2.8% |
| Fees | $5,623.74 | $1,147.14 |
| Net on closed or matched positions | −$9,400.64 | −$2,055.56 |
| After outstanding principal at risk | −$10,635.02 | −$2,303.51 |
| After another 1¢ per contract | −$13,001.37 | −$2,873.76 |
| Realized drawdown | $9,400.69 | $2,055.56 |
| Peak committed | $1,753.41 | $539.51 |
| Dollar-hours | 5,935.18 | 931.49 |
| Return on peak capital | -536.1% | -381.0% |
| Annualized on deployed dollar-time | -1,387,483.8% | -1,933,109.5% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Track the queue after each print to verify replenishment.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

7,625 entries, 7,553 closed or matched. Closed net was −$1,255.22 including fees on closed positions. Total fees across all orders were $805.24. Hit rate was 0.9%, drawdown $1,255.22 and peak capital $344.85. After charging outstanding principal and 1¢ extra per unit, the result was −$1,854.36.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
