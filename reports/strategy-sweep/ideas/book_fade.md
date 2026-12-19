# Book Fade

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

A large displayed queue may draw trades that overwhelm it. Buy NO when bid size is at least four times ask size and YES for the reverse.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. The larger queue can instead support the price.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 1,452,866 | 129,492 |
| Filled entries | 1,442,916 | 127,923 |
| Closed or matched | 1,388,283 | 123,441 |
| Still open | 54,633 | 4,482 |
| Event groups | 26,621 | 2,271 |
| Profitable fraction | 0.3% | 1.7% |
| Fees | $68,628.16 | $8,635.97 |
| Net on closed or matched positions | −$926,229.35 | −$42,189.47 |
| After outstanding principal at risk | −$1,093,888.98 | −$55,580.05 |
| After another 1¢ per contract | −$1,166,034.78 | −$61,976.20 |
| Realized drawdown | $926,236.03 | $42,189.47 |
| Peak committed | $175,980.22 | $15,117.78 |
| Dollar-hours | 882,004.44 | 28,922.02 |
| Return on peak capital | -526.3% | -279.1% |
| Annualized on deployed dollar-time | -919,923.8% | -1,277,849.2% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Compare outcomes with and without opposing prints at the larger queue.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

130,458 entries, 126,092 closed or matched. Closed net was −$32,267.79 including fees on closed positions. Total fees across all orders were $7,508.64. Hit rate was 0.3%, drawdown $32,267.79 and peak capital $14,422.51. After charging outstanding principal and 1¢ extra per unit, the result was −$51,904.31.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
