# Flow Post Fomc

**No qualifying holdout fill.**

## Hypothesis and test

The response to a Fed statement may spread across several minutes. Follow the side with at least 80% of volume when 25 or more contracts trade in a minute in the half hour starting at 2 pm Eastern on scheduled 2026 Fed statement dates.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. The first volume window covers the prior minute and can miss the release.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 0 | 0 |
| Filled entries | 0 | 0 |
| Closed or matched | 0 | 0 |
| Still open | 0 | 0 |
| Event groups | 0 | 0 |
| Profitable fraction | — | — |
| Fees | $0.00 | $0.00 |
| Net on closed or matched positions | $0.00 | $0.00 |
| After outstanding principal at risk | $0.00 | $0.00 |
| After another 1¢ per contract | $0.00 | $0.00 |
| Realized drawdown | $0.00 | $0.00 |
| Peak committed | $0.00 | $0.00 |
| Dollar-hours | 0.00 | 0.00 |
| Return on peak capital | — | — |
| Annualized on deployed dollar-time | — | — |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Retest after the first full minute of trading following each release.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

No matched entry in the new recording.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
