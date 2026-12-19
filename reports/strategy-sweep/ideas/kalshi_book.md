# Kalshi Book

**Closed trades did not cover costs on holdout.**

## Hypothesis and test

Kalshi depth may predict short-term moves after fees. Buy YES when bid size is at least four times ask size and NO for the reverse on Kalshi only.

Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time. A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order. Series fees and trading intensity vary.

| Metric | Development | Holdout |
|---|---:|---:|
| Attempts | 621,726 | 71,581 |
| Filled entries | 338,115 | 45,108 |
| Closed or matched | 325,346 | 44,246 |
| Still open | 12,769 | 862 |
| Event groups | 1,877 | 353 |
| Profitable fraction | 0.7% | 4.1% |
| Fees | $39,699.52 | $4,894.03 |
| Net on closed or matched positions | −$82,021.98 | −$11,351.11 |
| After outstanding principal at risk | −$117,039.46 | −$13,731.38 |
| After another 1¢ per contract | −$133,945.21 | −$15,986.78 |
| Realized drawdown | $82,024.90 | $11,351.11 |
| Peak committed | $36,483.46 | $3,271.78 |
| Dollar-hours | 182,715.82 | 6,543.96 |
| Return on peak capital | -224.8% | -346.9% |
| Annualized on deployed dollar-time | -393,240.5% | -1,519,502.6% |

The holdout cluster sign check after correction for 125 variants is 1. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.

## What would change the verdict

Check the effect across series with comparable fee schedules.

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)

## Prospective check

30,759 entries, 29,836 closed or matched. Closed net was −$5,509.17 including fees on closed positions. Total fees across all orders were $3,688.31. Hit rate was 0.7%, drawdown $5,509.17 and peak capital $2,854.72. After charging outstanding principal and 1¢ extra per unit, the result was −$9,573.31.

[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)
