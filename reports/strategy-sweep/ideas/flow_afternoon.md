# Flow Afternoon

**No qualifying holdout fill.**

## Hypothesis and test

US afternoon activity may support continued trading in one direction. Follow the side with at least 80% of volume when 25 or more contracts trade in a minute from noon until 6 pm Eastern.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Afternoon events can dominate the mix.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 44,074 | 0 |
| Filled entries | 41,326 | 0 |
| Closed or matched | 40,488 | 0 |
| Still open | 838 | 0 |
| Event groups | 2,696 | 0 |
| Profitable fraction | 4.2% | — |
| Fees | $4,461.17 | $0.00 |
| Net on closed or matched positions | −$8,902.30 | $0.00 |
| After outstanding principal at risk | −$10,820.42 | $0.00 |
| After another 1¢ per contract | −$12,886.72 | $0.00 |
| Realized drawdown | $8,902.30 | $0.00 |
| Peak committed | $2,758.06 | $0.00 |
| Dollar-hours | 11,342.43 | 0.00 |
| Return on peak capital | -322.8% | — |
| Annualized on deployed dollar-time | -687,543.7% | — |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Compare with evenings on the same markets over several days.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

No matched entry in the new recording.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
