# Gap P Take

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

Polymarket may lag Kalshi in equivalent pregame sports contracts. Take on Polymarket when Kalshi is at least 3¢ away at the midpoint. Follow the move or fade the gap, then seek an exit after a minute.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Only one venue is traded. News or different resolution rules can explain a persistent gap.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 1,303 | 389 |
| Filled entries | 1,240 | 381 |
| Closed or matched | 1,180 | 370 |
| Still open | 60 | 11 |
| Event groups | 78 | 34 |
| Profitable fraction | 0.0% | 0.0% |
| Fees | $102.61 | $33.22 |
| Net on closed or matched positions | −$1,177.32 | −$451.01 |
| After outstanding principal at risk | −$1,396.76 | −$496.87 |
| After another 1¢ per contract | −$1,458.76 | −$515.92 |
| Realized drawdown | $1,177.32 | $451.01 |
| Peak committed | $247.50 | $61.24 |
| Dollar-hours | 987.62 | 87.87 |
| Return on peak capital | -475.7% | -736.5% |
| Annualized on deployed dollar-time | -1,044,257.9% | -4,496,325.4% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Repeat with exchange clocks and independent matchups.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

156 entries, 149 closed or matched. Closed net was −$168.16 including fees on closed positions. Total fees across all orders were $12.94. Hit rate was 0.0%, drawdown $168.16 and peak capital $40.53. After charging outstanding principal and 1¢ extra per unit, the result was −$204.29.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
