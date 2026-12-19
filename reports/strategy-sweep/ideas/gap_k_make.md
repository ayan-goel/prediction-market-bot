# Gap K Make

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

Kalshi may lag Polymarket in equivalent pregame sports contracts. Make on Kalshi when Polymarket is at least 3¢ away at the midpoint. Follow the move or fade the gap, then seek an exit after a minute.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Only one venue is traded. News or different resolution rules can explain a persistent gap.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 3,346 | 731 |
| Filled entries | 3 | 2 |
| Closed or matched | 3 | 2 |
| Still open | 0 | 0 |
| Event groups | 2 | 1 |
| Profitable fraction | 0.0% | 0.0% |
| Fees | $0.03 | $0.22 |
| Net on closed or matched positions | −$0.08 | −$0.22 |
| After outstanding principal at risk | −$0.08 | −$0.22 |
| After another 1¢ per contract | −$0.23 | −$0.32 |
| Realized drawdown | $0.08 | $0.22 |
| Peak committed | $0.15 | $2.57 |
| Dollar-hours | 0.01 | 0.09 |
| Return on peak capital | -53.0% | -8.5% |
| Annualized on deployed dollar-time | -7,598,470.3% | -2,235,726.1% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Repeat with exchange clocks and independent matchups.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

No matched entry in the new recording.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
