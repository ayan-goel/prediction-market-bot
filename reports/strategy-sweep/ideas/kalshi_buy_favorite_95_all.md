# Kalshi Buy Favorite 95 All

**Indicative prices only. No depth evidence.**

Extreme prices may misstate outcome frequency. Test buy favorite at the 95% YES threshold in the all sample. Use the first qualifying observation per contract, five contracts held to settlement, and taker fees when quotes exist. The [historical study](../calibration/README.md) covers December 1–12 for development and December 13–17 for holdout.

| Period | Scenarios | Net | Hit rate | Fees | Drawdown | Peak tied | Annualized |
|---|---:|---:|---:|---:|---:|---:|---:|
| train | 629 | $12.46 | 99.0% | $3.14 | $10.79 | $14.94 | 35,912.6% |
| holdout | 299 | −$2.89 | 98.3% | $1.63 | $15.36 | $19.75 | -6,523.1% |


A new depth-checked replay with the same horizons and timestamps could change this verdict. Annualization ignores idle time.

[Catalog](../README.md) · [Historical ledger](../calibration/ledger.tsv)
