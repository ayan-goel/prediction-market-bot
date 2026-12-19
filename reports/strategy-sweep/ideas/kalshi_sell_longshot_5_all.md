# Kalshi Sell Longshot 5 All

**Indicative prices only. No depth evidence.**

Extreme prices may misstate outcome frequency. Test sell longshot at the 5% YES threshold in the all sample. Use the first qualifying observation per contract, five contracts held to settlement, and taker fees when quotes exist. The [historical study](../calibration/README.md) covers December 1–12 for development and December 13–17 for holdout.

| Period | Scenarios | Net | Hit rate | Fees | Drawdown | Peak tied | Annualized |
|---|---:|---:|---:|---:|---:|---:|---:|
| train | 876 | −$14.05 | 98.2% | $4.85 | $20.15 | $137.30 | -1,271.1% |
| holdout | 360 | −$7.52 | 98.1% | $2.03 | $19.96 | $93.51 | -1,818.7% |


A new depth-checked replay with the same horizons and timestamps could change this verdict. Annualization ignores idle time.

[Catalog](../README.md) · [Historical ledger](../calibration/ledger.tsv)
