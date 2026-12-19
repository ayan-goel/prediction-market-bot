# Kalshi Sell Longshot 5 Earlier

**Indicative prices only. No depth evidence.**

Extreme prices may misstate outcome frequency. Test sell longshot at the 5% YES threshold in the earlier sample. Use the first qualifying observation per contract, five contracts held to settlement, and taker fees when quotes exist. The [historical study](../calibration/README.md) covers December 1–12 for development and December 13–17 for holdout.

| Period | Scenarios | Net | Hit rate | Fees | Drawdown | Peak tied | Annualized |
|---|---:|---:|---:|---:|---:|---:|---:|
| train | 137 | −$7.52 | 97.1% | $0.92 | $10.90 | $127.48 | -706.3% |
| holdout | 54 | −$19.97 | 90.7% | $0.37 | $20.90 | $83.56 | -5,183.8% |


A new depth-checked replay with the same horizons and timestamps could change this verdict. Annualization ignores idle time.

[Catalog](../README.md) · [Historical ledger](../calibration/ledger.tsv)
