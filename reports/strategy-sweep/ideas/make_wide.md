# Make Wide

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

A short queue and two-way activity may allow spread capture. Join the shorter queue at spreads of at least 3¢ with buys and sells in the last minute. Skip equal queues.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Earlier trades can occur far from the current quotes.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 7,072 | 2,490 |
| Filled entries | 1,209 | 566 |
| Closed or matched | 1,178 | 557 |
| Still open | 31 | 9 |
| Event groups | 187 | 56 |
| Profitable fraction | 26.5% | 31.2% |
| Fees | $69.42 | $35.21 |
| Net on closed or matched positions | −$227.05 | −$81.32 |
| After outstanding principal at risk | −$251.95 | −$97.11 |
| After another 1¢ per contract | −$307.94 | −$122.73 |
| Realized drawdown | $229.40 | $82.31 |
| Peak committed | $54.09 | $71.07 |
| Dollar-hours | 170.98 | 47.12 |
| Return on peak capital | -419.8% | -114.4% |
| Annualized on deployed dollar-time | -1,163,247.3% | -1,511,824.3% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Restrict prints to current prices and check whether fills still cover exits.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

84 entries, 81 closed or matched. Closed net was −$26.79 including fees on closed positions. Total fees across all orders were $5.18. Hit rate was 30.9%, drawdown $26.79 and peak capital $17.13. After charging outstanding principal and 1¢ extra per unit, the result was −$33.83.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
