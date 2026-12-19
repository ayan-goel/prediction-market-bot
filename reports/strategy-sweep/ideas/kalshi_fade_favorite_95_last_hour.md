# Kalshi Fade Favorite 95 Last Hour

**Indicative prices only. No depth evidence.**

Extreme prices may misstate outcome frequency. Test fade favorite at the 95% YES threshold in the last hour sample. Use the first qualifying observation per contract, five contracts held to settlement, and taker fees when quotes exist. The [historical study](../calibration/README.md) covers December 1–12 for development and December 13–17 for holdout.

| Period | Scenarios | Net | Hit rate | Fees | Drawdown | Peak tied | Annualized |
|---|---:|---:|---:|---:|---:|---:|---:|
| train | 628 | −$23.43 | 1.0% | $3.43 | $31.02 | $0.63 | -4,092,472.9% |
| holdout | 296 | −$1.96 | 1.7% | $1.73 | $11.57 | $0.69 | -417,051.5% |


A new depth-checked replay with the same horizons and timestamps could change this verdict. Annualization ignores idle time.

[Catalog](../README.md) · [Historical ledger](../calibration/ledger.tsv)
