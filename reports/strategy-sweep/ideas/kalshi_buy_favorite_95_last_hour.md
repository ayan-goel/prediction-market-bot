# Kalshi Buy Favorite 95 Last Hour

**Indicative prices only. No depth evidence.**

Extreme prices may misstate outcome frequency. Test buy favorite at the 95% YES threshold in the last hour sample. Use the first qualifying observation per contract, five contracts held to settlement, and taker fees when quotes exist. The [historical study](../calibration/README.md) covers December 1–12 for development and December 13–17 for holdout.

| Period | Scenarios | Net | Hit rate | Fees | Drawdown | Peak tied | Annualized |
|---|---:|---:|---:|---:|---:|---:|---:|
| train | 628 | $12.32 | 99.0% | $3.12 | $10.79 | $14.94 | 51,158.5% |
| holdout | 296 | −$3.26 | 98.3% | $1.60 | $15.36 | $14.76 | -21,514.9% |


A new depth-checked replay with the same horizons and timestamps could change this verdict. Annualization ignores idle time.

[Catalog](../README.md) · [Historical ledger](../calibration/ledger.tsv)
