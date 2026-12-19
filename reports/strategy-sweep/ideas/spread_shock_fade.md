# Spread Shock Fade

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

A withdrawn quote can briefly distort the midpoint. Fade a one-minute midpoint change of at least 2¢ if the spread widens by at least 3¢.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Crossing the wider spread can consume the reversal.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 119,512 | 8,640 |
| Filled entries | 109,042 | 7,066 |
| Closed or matched | 106,031 | 6,952 |
| Still open | 3,011 | 114 |
| Event groups | 8,304 | 439 |
| Profitable fraction | 0.9% | 4.4% |
| Fees | $6,448.62 | $633.57 |
| Net on closed or matched positions | −$202,158.21 | −$7,440.92 |
| After outstanding principal at risk | −$213,750.77 | −$7,844.31 |
| After another 1¢ per contract | −$219,202.87 | −$8,197.61 |
| Realized drawdown | $202,158.21 | $7,440.92 |
| Peak committed | $13,961.29 | $1,154.29 |
| Dollar-hours | 43,871.98 | 1,289.88 |
| Return on peak capital | -1,448.0% | -644.6% |
| Annualized on deployed dollar-time | -4,036,531.0% | -5,053,364.9% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Measure whether the entry and exit quotes recover enough to cover both crossings.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)
