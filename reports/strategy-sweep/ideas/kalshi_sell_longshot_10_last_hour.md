# Kalshi Sell Longshot 10 Last Hour

**Indicative prices only. No depth evidence.**

Extreme prices may misstate outcome frequency. Test sell longshot at the 10% YES threshold in the last hour sample. Use the first qualifying observation per contract, five contracts held to settlement, and taker fees when quotes exist. The [historical study](../calibration/README.md) covers December 1–12 for development and December 13–17 for holdout.

| Period | Scenarios | Net | Hit rate | Fees | Drawdown | Peak tied | Annualized |
|---|---:|---:|---:|---:|---:|---:|---:|
| train | 931 | −$12.32 | 96.7% | $10.10 | $24.50 | $48.45 | -14,813.7% |
| holdout | 374 | −$14.05 | 96.5% | $3.63 | $28.61 | $34.16 | -25,423.9% |


A new depth-checked replay with the same horizons and timestamps could change this verdict. Annualization ignores idle time.

[Catalog](../README.md) · [Historical ledger](../calibration/ledger.tsv)
