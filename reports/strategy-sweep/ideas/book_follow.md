# Book Follow

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

The smaller queue may disappear first. Buy YES when bid size is at least four times ask size and NO for the reverse.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Large displayed orders may disappear before trading.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 1,880,969 | 156,460 |
| Filled entries | 1,506,291 | 126,666 |
| Closed or matched | 1,455,903 | 122,593 |
| Still open | 50,388 | 4,073 |
| Event groups | 26,035 | 2,240 |
| Profitable fraction | 0.3% | 1.6% |
| Fees | $75,739.24 | $8,511.27 |
| Net on closed or matched positions | −$943,750.72 | −$40,287.76 |
| After outstanding principal at risk | −$1,093,559.21 | −$52,885.50 |
| After another 1¢ per contract | −$1,168,873.76 | −$59,218.80 |
| Realized drawdown | $943,750.72 | $40,287.76 |
| Peak committed | $156,664.97 | $14,157.69 |
| Dollar-hours | 777,741.22 | 26,210.36 |
| Return on peak capital | -602.4% | -284.6% |
| Annualized on deployed dollar-time | -1,062,982.9% | -1,346,493.5% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Check whether the thinner side trades through before the deeper side.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

134,095 entries, 130,035 closed or matched. Closed net was −$32,160.32 including fees on closed positions. Total fees across all orders were $7,860.62. Hit rate was 0.4%, drawdown $32,160.32 and peak capital $12,827.98. After charging outstanding principal and 1¢ extra per unit, the result was −$50,450.21.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
