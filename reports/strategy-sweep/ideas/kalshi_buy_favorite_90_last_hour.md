# Kalshi Buy Favorite 90 Last Hour

**Indicative prices only. No depth evidence.**

Extreme prices may misstate outcome frequency. Test buy favorite at the 90% YES threshold in the last hour sample. Use the first qualifying observation per contract, five contracts held to settlement, and taker fees when quotes exist. The [historical study](../calibration/README.md) covers December 1–12 for development and December 13–17 for holdout.

| Period | Scenarios | Net | Hit rate | Fees | Drawdown | Peak tied | Annualized |
|---|---:|---:|---:|---:|---:|---:|---:|
| train | 772 | $21.13 | 97.5% | $8.22 | $20.12 | $14.94 | 65,181.8% |
| holdout | 363 | $24.81 | 98.1% | $4.22 | $14.98 | $19.40 | 73,162.7% |


A new depth-checked replay with the same horizons and timestamps could change this verdict. Annualization ignores idle time.

[Catalog](../README.md) · [Historical ledger](../calibration/ledger.tsv)
