# Six hours of paper market making

**The broad pilot finished at +$2.93 after modeled fees and verified settlements.** One position remained open. This was a single six-hour window on December 18, 2026, from 2:30 to 8:30 p.m. Eastern. No money moved. The results do not establish an edge.

## Where the money came from

The live engine showed **−$14.91**. It valued a missing exit at the worst binary payout, even after the market had settled and its book disappeared. I checked the public results for all 17 nonzero positions. Fifteen Kalshi markets and one Polymarket market had resolved before the cutoff. Replacing their stale marks added $17.84, without changing a single fill or risk decision.

| Final state | Markets | Paper P&L |
|---|---:|---:|
| Flat from simulated trades | 21 | −$0.2987 |
| Reconciled to public payouts | 16 | +$3.4810 |
| Unresolved, marked to the ask | 1 | −$0.2500 |
| **Total** | **38** | **+$2.9323** |

The remaining position was short five Kalshi tennis contracts at an exit mark of $0.87. The three largest payout corrections were $5 each. A single five-contract outcome can move P&L by more than the entire gain. The 21 markets where the strategy exited through trades lost money in aggregate.

The $10 loss stop halted new quotes about 98 minutes in. A disconnect briefly marked a five-unit Polymarket short at $1. The replacement ask was $0.001. The stop stayed on after the quote recovered. The remaining 58.7 units kept changing value. [Stop timeline and methods](methods.md) · [Accounting by market](accounting.tsv) · [Verified payouts](outcomes.tsv)

![Unadjusted live equity and signed price movements after simulated fills](paper.png)

The left chart shows the original live marks before reconciliation. On the right, the midpoint moved against the simulated maker by 2.96¢ on average after 60 seconds. The fill price still beat the future midpoint by 3.40¢ after fees on 144 measurable fills. That midpoint was not necessarily an executable exit. The chart counts each partial fill equally.

## Did external pricing help?

Both replays used the same 1,667-market tape, the same windows with a current external estimate and the same fees and risk limits. Only valuation changed. This is a separate experiment from the broad pilot.

| Valuation | Fills | Open markets | Marked P&L | Mean net markout at 60 s | Loss stop |
|---|---:|---:|---:|---:|---|
| Book microprice | 19 | 2 | +$0.44 | −0.54¢ | No |
| External estimate | 8 | 7 | +$2.63 | +0.09¢ | Yes |

The external strategy finished $2.20 ahead, but all seven filled markets still had open inventory. A single Detroit hockey position accounted for $1.50 of the gain. Eight fills and a triggered loss stop give little basis for extrapolation. [Replay positions](paired.tsv)

## Did prices move toward fair value?

Out of 7,207 comparisons, 1,135 differed by at least 2¢. At five minutes, **94 of 1,072 measurable gaps narrowed** (8.8%). Another 879 midpoints were unchanged. Mean signed movement toward the starting estimate was −0.004¢. At one minute, 44 of 1,122 gaps narrowed (3.9%).

| Reference | Gaps of at least 2¢ / observations | Narrowed after 5 min | Mean move toward estimate |
|---|---:|---:|---:|
| NBA, Kalshi | 138 / 2,415 | 10 / 132 | −0.148¢ |
| NBA, Polymarket | 89 / 1,592 | 5 / 82 | +0.012¢ |
| NHL, Kalshi | 1 / 1,598 | 0 / 1 | 0¢ |
| NHL, Polymarket | 0 / 447 | — | — |
| Fed funds futures | 39 / 73 | 0 / 37 | 0¢ |
| 10-year yield proxy | 12 / 66 | 0 / 10 | 0¢ |
| WTI futures | 236 / 259 | 59 / 222 | +0.070¢ |
| Cleveland Fed CPI nowcast | 340 / 477 | 5 / 323 | +0.009¢ |
| New York City weather | 280 / 280 | 15 / 265 | −0.015¢ |

WTI had the most frequent narrowing, but the average move was under a tenth of a cent. Weather showed persistent disagreement, which calls for checking forecast calibration. The CPI estimate came from a nowcast. No matching free CPI futures quote was verified. [Full reversion results](reversion.tsv) · [Source assumptions](../../docs/references.md)

## What to retest

Of 1,834 contracts passing the liquidity and coverage filters, 1,080 had a positive screening score. These are the highest-ranked examples. Net markout assumes a fill at the touch before measuring the future midpoint. It ignores the queue. **None of these three received a simulated fill.**

| Market | Median spread | Thin-side depth | Proxy observations | Net at 60 s |
|---|---:|---:|---:|---:|
| Polymarket · Professor X dies in Avengers Doomsday | 19.6¢ | 19.9 | 30 | +8.02¢ |
| Kalshi · Tre Lamb as Wake Forest’s next head coach | 5¢ | 19.9 | 130 | +3.45¢ |
| Kalshi · BYU reaches 225 receiving yards | 7¢ | 8.0 | 74 | +3.32¢ |

Retest coaching markets first. The strongest movie result barely met the 30-observation cutoff. For the next run, verify settlement handling in the live risk calculation and test exits on a fresh day before tuning entry prices. [Top 50](candidates.tsv) · [Pilot inventory before reconciliation](inventory.tsv)

## Recording coverage

| Venue | Books observed | Trade prints | Reconnects | Virtual fills |
|---|---:|---:|---:|---:|
| Kalshi | 46,644 | 1,917,644 | 103 | 153 |
| Polymarket | 114,527 | 238,040 | 807 | 1 |

The recorder stored 905,244,760 events in 8.9 GiB. It saw 132,779 of 133,210 initial books and all 28,392 later additions. The 910 reconnects caused 487,710 market invalidations across affected subscriptions. Lost trades cannot be reconstructed from replacement snapshots. The pilot submitted 10,020 virtual quotes across 82 markets and charged $0.8656 in modeled fees. [Raw summary](summary.json)
