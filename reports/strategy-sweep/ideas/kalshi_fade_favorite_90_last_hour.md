# Kalshi Fade Favorite 90 Last Hour

**Indicative prices only. No depth evidence.**

Extreme prices may misstate outcome frequency. Test fade favorite at the 90% YES threshold in the last hour sample. Use the first qualifying observation per contract, five contracts held to settlement, and taker fees when quotes exist. The [historical study](../calibration/README.md) covers December 1–12 for development and December 13–17 for holdout.

| Period | Scenarios | Net | Hit rate | Fees | Drawdown | Peak tied | Annualized |
|---|---:|---:|---:|---:|---:|---:|---:|
| train | 772 | −$44.52 | 2.5% | $8.63 | $56.51 | $1.05 | -2,998,578.4% |
| holdout | 363 | −$36.39 | 1.9% | $4.40 | $39.27 | $1.61 | -1,530,948.7% |


A new depth-checked replay with the same horizons and timestamps could change this verdict. Annualization ignores idle time.

[Catalog](../README.md) · [Historical ledger](../calibration/ledger.tsv)
