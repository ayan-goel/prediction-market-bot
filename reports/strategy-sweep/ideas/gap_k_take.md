# Gap K Take

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

Kalshi may lag Polymarket in equivalent pregame sports contracts. Take on Kalshi when Polymarket is at least 3¢ away at the midpoint. Follow the move or fade the gap, then seek an exit after a minute.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Only one venue is traded. News or different resolution rules can explain a persistent gap.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 2,022 | 405 |
| Filled entries | 522 | 199 |
| Closed or matched | 470 | 189 |
| Still open | 52 | 10 |
| Event groups | 67 | 26 |
| Profitable fraction | 0.0% | 0.0% |
| Fees | $45.65 | $18.19 |
| Net on closed or matched positions | −$164.07 | −$49.97 |
| After outstanding principal at risk | −$245.50 | −$63.89 |
| After another 1¢ per contract | −$271.60 | −$73.84 |
| Realized drawdown | $164.07 | $49.97 |
| Peak committed | $83.89 | $17.88 |
| Dollar-hours | 301.02 | 26.74 |
| Return on peak capital | -195.6% | -279.4% |
| Annualized on deployed dollar-time | -477,454.0% | -1,636,886.1% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Repeat with exchange clocks and independent matchups.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

101 entries, 94 closed or matched. Closed net was −$21.27 including fees on closed positions. Total fees across all orders were $11.58. Hit rate was 0.0%, drawdown $21.27 and peak capital $11.31. After charging outstanding principal and 1¢ extra per unit, the result was −$34.33.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
