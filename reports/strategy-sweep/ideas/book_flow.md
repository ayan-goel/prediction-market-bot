# Book Flow

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

Resting depth and aggressive trades together may predict continuation. Follow the side with at least 80% of volume when 25 or more contracts trade in a minute when the supporting queue is at least four times the opposite queue.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Both signals could reflect the same trade removing depth.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 23,076 | 7,240 |
| Filled entries | 17,648 | 4,856 |
| Closed or matched | 17,444 | 4,816 |
| Still open | 204 | 40 |
| Event groups | 1,623 | 412 |
| Profitable fraction | 5.5% | 8.8% |
| Fees | $2,029.01 | $505.45 |
| Net on closed or matched positions | −$3,771.26 | −$997.79 |
| After outstanding principal at risk | −$4,387.80 | −$1,138.91 |
| After another 1¢ per contract | −$5,270.20 | −$1,381.71 |
| Realized drawdown | $3,771.64 | $997.79 |
| Peak committed | $918.41 | $285.02 |
| Dollar-hours | 2,891.82 | 447.44 |
| Return on peak capital | -410.6% | -350.1% |
| Annualized on deployed dollar-time | -1,142,403.5% | -1,953,459.6% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Compare against the flow rule alone on independent events.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

2,188 entries, 2,160 closed or matched. Closed net was −$350.94 including fees on closed positions. Total fees across all orders were $204.71. Hit rate was 3.6%, drawdown $350.98 and peak capital $114.82. After charging outstanding principal and 1¢ extra per unit, the result was −$538.48.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
