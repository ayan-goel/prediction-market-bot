# Kalshi Sell Longshot 10 Earlier

**Indicative prices only. No depth evidence.**

Extreme prices may misstate outcome frequency. Test sell longshot at the 10% YES threshold in the earlier sample. Use the first qualifying observation per contract, five contracts held to settlement, and taker fees when quotes exist. The [historical study](../calibration/README.md) covers December 1–12 for development and December 13–17 for holdout.

| Period | Scenarios | Net | Hit rate | Fees | Drawdown | Peak tied | Annualized |
|---|---:|---:|---:|---:|---:|---:|---:|
| train | 228 | −$39.07 | 93.4% | $2.57 | $41.04 | $188.94 | -2,227.5% |
| holdout | 90 | −$30.68 | 90.0% | $1.03 | $31.43 | $140.80 | -4,715.5% |


A new depth-checked replay with the same horizons and timestamps could change this verdict. Annualization ignores idle time.

[Catalog](../README.md) · [Historical ledger](../calibration/ledger.tsv)
