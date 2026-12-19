# Independent paper test · December 18, 2026

**The selective strategy lost $5.39 after fees and verified payouts.** The corrected baseline gained $0.36 and the original bot gained $0.52 on the same recording after reconciliation. Keep the accounting and disconnect fixes. Leave the selective strategy experimental. Neither small gain establishes a repeatable edge.

The live test ran for 135 minutes, from 8:52 to 11:07 p.m. Eastern. It recorded 132,531,215 events, including 924,451 trade prints. The recorder saw 12,214 of the 12,215 subscribed books, with no detected sequence gaps or reconnects. No exchange orders were sent.

## Same markets, different strategies

| Policy | Fills | Modeled fees | Engine P&L | Reconciled P&L | Open markets | 60 s net markout |
|---|---:|---:|---:|---:|---:|---:|
| Original replay | 40 | $0.04 | −$19.48 | +$0.52 | 2 | +1.528¢ |
| Corrected baseline replay | 232 | $0.06 | −$1.09 | +$0.36 | 16 | +0.809¢ |
| Selective live and replay | 348 | $0.13 | −$5.39 | −$5.39 | 18 | +0.225¢ |

The original policy hit its loss stop. Four missing exit marks understated its result by $5 each. The corrected baseline traded some markets outside the live strategy's holdings. Their settlement messages were absent from the live tape, so public results added $1.45 in the cutoff audit. The live strategy applied all seven of its verified outcomes during recording. Its fills and market summaries matched replay byte for byte. Reconciliation changed its total by less than a cent.

The selective policy generated 50% more fills than the corrected baseline and finished $5.75 behind it. Midpoints moved against the simulated maker by 0.371¢ on average after one minute, compared with 0.313¢ for the corrected baseline. Capturing part of the spread did not cover losses on inventory carried to settlement. The seven settled markets lost $7.29 in aggregate. Eighteen open markets contributed +$2.00 in marked value, including three positions using last reliable marks. Final payouts can still change the result.

![Selective policy equity after fees and signed movements after simulated fills](paper.png)

[Independent comparison](independent.tsv) · [Position breakdown](accounting.md) · [Run totals](summary.json) · [Verified outcomes](outcomes.tsv)

## Did broader reference coverage help?

Prices were available for 301 distinct contracts across three dates, up from 23 under the original single-date filter. Using the same quote policy, the number of contracts quoted rose from 7 to 26. **Both configurations filled only twice.** Those were two partial executions totaling five contracts in the same New York temperature market. Both lost $0.40 on the remaining position. The wider reference set produced no additional fills.

Of 7,022 five-minute comparisons, 1,019 differed by at least 2¢. After five minutes, 77 of the 979 measurable gaps narrowed, 857 midpoints were unchanged and 45 moved away. Average movement toward the reference was 0.042¢. These observations do not show an executable edge. Futures references that failed freshness checks were excluded. [Reversion by source](reversion.tsv)

## What the earlier recording showed

| Strategy | Development P&L | Holdout P&L | Holdout fills |
|---|---:|---:|---:|
| Original | −$10.15 | −$1.76 | 270 |
| Corrected baseline | −$14.45 | −$3.02 | 249 |
| Queue activity ranking | −$18.99 | −$6.75 | 264 |
| Plus adverse-side protection | −$19.91 | −$1.93 | 339 |
| Plus inventory age skew | −$19.91 | −$1.93 | 339 |
| Selective entry rule | −$4.72 | −$3.10 | 150 |

The selective rule improved development P&L and failed to beat the corrected baseline in either later window. The added inventory skew did not change the historical results. The external-price baseline gained $3.96 on 15 holdout fills with nine positions still open, then lost money in the independent test. These comparisons use the [preselected subset](design.md) of the original tape. The first full pilot's +$2.93 used a different universe and a continuous account.

## What changed

- Verified payouts now close paper positions and release exposure. The first pilot regression test reproduces the original −$14.91 and the corrected +$2.93.
- A disconnected, crossed or one-sided book clears quotes and holds the last reliable exit mark. A valid replacement or settlement can still trigger the loss limit. The new window had zero reconnects versus 910 previously, but used 21 initial connections versus 242 and a shorter period. The test does not isolate the effect of heartbeat changes.
- The new policies test recent traded volume relative to queue depth, side-specific adverse moves, inventory age and two-sided activity. The corrected baseline remains the default.

The next useful test is to cap exposure to related live sports outcomes and measure whether inventory can be exited before resolution. Three NBA player scoring positions accounted for $5.60 of losses. That observation is a hypothesis for a new day, not a reason to retroactively discard those trades.

[Historical comparisons](historical.tsv) · [Protocol](design.md) · [Strategy and risk details](../../docs/methods.md)
