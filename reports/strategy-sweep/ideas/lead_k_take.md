# Lead K Take

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

Kalshi may lag Polymarket in equivalent pregame sports contracts. Take on Kalshi when Polymarket moves by at least 3¢ while the follower moves at most 1¢ over one minute. Follow the move or fade the gap, then seek an exit after a minute.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Only one venue is traded. News or different resolution rules can explain a persistent gap.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 148 | 67 |
| Filled entries | 99 | 47 |
| Closed or matched | 77 | 43 |
| Still open | 22 | 4 |
| Event groups | 42 | 15 |
| Profitable fraction | 0.0% | 0.0% |
| Fees | $6.58 | $3.50 |
| Net on closed or matched positions | −$25.33 | −$9.47 |
| After outstanding principal at risk | −$109.03 | −$18.50 |
| After another 1¢ per contract | −$113.98 | −$20.85 |
| Realized drawdown | $25.33 | $9.47 |
| Peak committed | $86.20 | $14.60 |
| Dollar-hours | 349.63 | 13.68 |
| Return on peak capital | -29.4% | -64.9% |
| Annualized on deployed dollar-time | -63,464.6% | -606,228.8% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Repeat with exchange clocks and independent matchups.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

23 entries, 18 closed or matched. Closed net was −$3.60 including fees on closed positions. Total fees across all orders were $2.20. Hit rate was 0.0%, drawdown $3.60 and peak capital $19.07. After charging outstanding principal and 1¢ extra per unit, the result was −$19.15.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
