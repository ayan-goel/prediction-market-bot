# Lead P Take

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

Polymarket may lag Kalshi in equivalent pregame sports contracts. Take on Polymarket when Kalshi moves by at least 3¢ while the follower moves at most 1¢ over one minute. Follow the move or fade the gap, then seek an exit after a minute.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Only one venue is traded. News or different resolution rules can explain a persistent gap.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 43 | 4 |
| Filled entries | 43 | 4 |
| Closed or matched | 41 | 4 |
| Still open | 2 | 0 |
| Event groups | 14 | 1 |
| Profitable fraction | 0.0% | 0.0% |
| Fees | $3.86 | $0.25 |
| Net on closed or matched positions | −$53.32 | −$3.10 |
| After outstanding principal at risk | −$59.91 | −$3.10 |
| After another 1¢ per contract | −$62.06 | −$3.30 |
| Realized drawdown | $53.32 | $3.10 |
| Peak committed | $16.02 | $4.67 |
| Dollar-hours | 16.96 | 0.44 |
| Return on peak capital | -332.8% | -66.4% |
| Annualized on deployed dollar-time | -2,754,316.6% | -6,131,159.2% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Repeat with exchange clocks and independent matchups.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

No matched entry in the new recording.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
