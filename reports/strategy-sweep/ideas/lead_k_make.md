# Lead K Make

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

Kalshi may lag Polymarket in equivalent pregame sports contracts. Make on Kalshi when Polymarket moves by at least 3¢ while the follower moves at most 1¢ over one minute. Follow the move or fade the gap, then seek an exit after a minute.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Only one venue is traded. News or different resolution rules can explain a persistent gap.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 193 | 98 |
| Filled entries | 1 | 1 |
| Closed or matched | 1 | 1 |
| Still open | 0 | 0 |
| Event groups | 1 | 1 |
| Profitable fraction | 0.0% | 0.0% |
| Fees | $0.01 | $0.08 |
| Net on closed or matched positions | −$0.06 | −$0.08 |
| After outstanding principal at risk | −$0.06 | −$0.08 |
| After another 1¢ per contract | −$0.11 | −$0.13 |
| Realized drawdown | $0.06 | $0.08 |
| Peak committed | $0.10 | $3.72 |
| Dollar-hours | 0.00 | 0.06 |
| Return on peak capital | -54.3% | -2.3% |
| Annualized on deployed dollar-time | -28,551,748.5% | -1,192,070.8% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Repeat with exchange clocks and independent matchups.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

No matched entry in the new recording.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
