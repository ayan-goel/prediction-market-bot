# Forward forecasts

[Journal and delayed execution](live.py) · [Public data adapters](feeds.py) · [Settlement and restart tests](test_live.py) · [Report reader](report.py) · [Methods and original data](../../reports/forward)

| Model | Status on December 28 |
| --- | --- |
| [NBA](nba) | Live baseline under observation. Injury corrections lost to the midpoint on 578 held-out games. |
| [CPI and payrolls](economics) | Waiting for official releases |
| [Headlines and politics](headlines) | Awaiting outcomes |
| [Billboard ranks](charts) | Awaiting outcomes |
| [Worldwide earthquakes](earthquakes) | Awaiting month-end outcomes |
| [BTC and ETH](crypto) | New entries paused |
| [Daily high temperatures](../weather) | New entries paused |
| [College basketball](../college) | Recording forecast and line movement |
| [Passive quotes](../slow) | Observing queue depth and subsequent trades |

See [operating instructions](../README.md) for the full service. One process owns the journal across sleep intervals. A separate lock protects each append cycle. Never rewrite, duplicate or backfill a recorded forecast. The [stop timestamp](stop_epoch.txt) also applies to settlement collection.
