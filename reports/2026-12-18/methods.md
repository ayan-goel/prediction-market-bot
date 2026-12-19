# December 18 pilot design

The live account used simulated cash and positions only. It followed Kalshi singles with positive trailing daily volume and one outcome per active Polymarket binary book. The starting census fixed the comparison cohort. Later listings could receive data but could not enter the daily rankings.

The recorder began at 2:30 p.m. Eastern. The separate reference collector started at 2:47 p.m. Eastern and completed 69 rounds. Across the day it received 7,418 estimates from these sources.

| Source | Unique contract IDs | Price updates | Last accepted, Eastern |
|---|---:|---:|---:|
| NBA consensus | 126 | 4,570 | 7:57 p.m. |
| NHL consensus | 38 | 2,214 | 8:27 p.m. |
| Fed funds | 2 | 76 | 5:57 p.m. |
| WTI | 8 | 312 | 5:57 p.m. |
| Treasury yield proxy | 2 | 66 | 5:27 p.m. |
| Cleveland Fed CPI nowcast | 9 | 108 | 8:17 p.m. |
| NWS high temperature | 6 | 72 | 8:17 p.m. |

The median NBA price used six independent sportsbook groups and the median NHL price used seven. Expired and missing references never admitted new quotes. Late futures checks often failed validation, so the available windows are shorter than the sports windows. CPI uses a nowcast because no matching free futures quote was verified.

The controlled replays use the same subset of the original tape and the same reference availability. The control uses the book microprice for valuation. The comparison uses the external estimate. Both retain portfolio limits, latency, inventory skew and maker fees. The original broad pilot has a different universe and is a separate experiment.

At five-minute boundaries, a signal requires at least a 2¢ difference between an eligible midpoint and the then-available reference. A smaller absolute difference at the horizon counts as reversion. A missing endpoint or intervening disconnect excludes that horizon. Signed movement is positive toward the original reference. Complementary contracts, related strikes and repeated samples are correlated. No independent-trial significance is assumed.

See [paper accounting and liquidity rankings](../../docs/methods.md) and [reference calculations](../../docs/references.md).

## What tripped the loss limit

The first sampled halt appeared 5,907 seconds into the session, after a Polymarket disconnect. At about 5,903 seconds the archive records a gap for a short position of five units in the Avice Team first outcome of the Dota 2 Game 2 market. The simulator temporarily marked the missing ask at $1. About six seconds later the replacement snapshot showed a $0.001 ask. That restored $4.995 in marked value without a trade.

The loss stop remained latched as designed. The P&L sample just before the gap was −$5.81, the first stopped sample was −$10.76, and the next was −$5.76. No fills occurred after the halt. Open positions remained exposed to changing prices and missing books. A loss trigger stops new risk but cannot guarantee a final loss ceiling.

## Reconcile the live ending marks

All 154 fills were independently summed from signed quantities, execution prices and fees. The results matched the recorder’s cash and positions by market. The [outcomes](outcomes.tsv) list public Kalshi settlement timestamps and the Polymarket closure time. The Polymarket token was matched by ID against the CLOB winner and its automatically resolved market in Gamma. The last simulated fill in each of those markets preceded its resolution.

Run this command from the repository root to reproduce the adjustment. For each verified resolution by the cutoff, replace the book mark with signed quantity times payout plus cash. Cash already includes fees. Leave every other mark unchanged.

```bash
cd reports/2026-12-18
uv run --project ../../research --frozen ../../research/settlements.py inventory.tsv outcomes.tsv 2026-12-19T01:30:48Z accounting.tsv
```

The raw summary and live chart intentionally retain the values the risk engine saw. The corrected total applies to the original fills only. It does not simulate what would have happened had the quotes stayed active.
