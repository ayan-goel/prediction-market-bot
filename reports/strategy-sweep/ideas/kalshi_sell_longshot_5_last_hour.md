# Kalshi Sell Longshot 5 Last Hour

**Indicative prices only. No depth evidence.**

Extreme prices may misstate outcome frequency. Test sell longshot at the 5% YES threshold in the last hour sample. Use the first qualifying observation per contract, five contracts held to settlement, and taker fees when quotes exist. The [historical study](../calibration/README.md) covers December 1–12 for development and December 13–17 for holdout.

| Period | Scenarios | Net | Hit rate | Fees | Drawdown | Peak tied | Annualized |
|---|---:|---:|---:|---:|---:|---:|---:|
| train | 748 | −$5.97 | 98.4% | $3.98 | $18.80 | $34.33 | -11,840.0% |
| holdout | 311 | −$1.99 | 98.4% | $1.70 | $15.10 | $24.72 | -4,745.8% |


A new depth-checked replay with the same horizons and timestamps could change this verdict. Annualization ignores idle time.

[Catalog](../README.md) · [Historical ledger](../calibration/ledger.tsv)
