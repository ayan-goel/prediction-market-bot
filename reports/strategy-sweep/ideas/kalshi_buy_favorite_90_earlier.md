# Kalshi Buy Favorite 90 Earlier

**Indicative prices only. No depth evidence.**

Extreme prices may misstate outcome frequency. Test buy favorite at the 90% YES threshold in the earlier sample. Use the first qualifying observation per contract, five contracts held to settlement, and taker fees when quotes exist. The [historical study](../calibration/README.md) covers December 1–12 for development and December 13–17 for holdout.

| Period | Scenarios | Net | Hit rate | Fees | Drawdown | Peak tied | Annualized |
|---|---:|---:|---:|---:|---:|---:|---:|
| train | 5 | $1.17 | 100.0% | $0.08 | $0.00 | $9.58 | 2,477.6% |
| holdout | 6 | $1.31 | 100.0% | $0.09 | $0.00 | $14.44 | 2,300.5% |


A new depth-checked replay with the same horizons and timestamps could change this verdict. Annualization ignores idle time.

[Catalog](../README.md) · [Historical ledger](../calibration/ledger.tsv)
