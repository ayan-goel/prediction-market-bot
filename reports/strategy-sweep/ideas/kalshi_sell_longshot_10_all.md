# Kalshi Sell Longshot 10 All

**Indicative prices only. No depth evidence.**

Extreme prices may misstate outcome frequency. Test sell longshot at the 10% YES threshold in the all sample. Use the first qualifying observation per contract, five contracts held to settlement, and taker fees when quotes exist. The [historical study](../calibration/README.md) covers December 1–12 for development and December 13–17 for holdout.

| Period | Scenarios | Net | Hit rate | Fees | Drawdown | Peak tied | Annualized |
|---|---:|---:|---:|---:|---:|---:|---:|
| train | 1134 | −$45.31 | 96.1% | $12.40 | $55.73 | $198.26 | -2,506.3% |
| holdout | 451 | −$26.87 | 96.0% | $4.50 | $39.75 | $150.75 | -3,946.4% |


A new depth-checked replay with the same horizons and timestamps could change this verdict. Annualization ignores idle time.

[Catalog](../README.md) · [Historical ledger](../calibration/ledger.tsv)
