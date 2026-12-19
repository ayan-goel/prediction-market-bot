# Where the selective policy lost money

The 135-minute run began at 8:52 p.m. Eastern on December 18. Each of the 348 paper fills was checked against price, signed size, fees, running cash and position. Seven public settlements were applied during recording. The independent ledger and the live engine both ended at −$5.391884 after $0.1261 in modeled fees.

| Position at cutoff | Markets | Fills | Net P&L |
|---|---:|---:|---:|
| Fully exited through trading | 23 | 173 | −$0.0940 |
| Settled by a verified payout | 7 | 23 | −$7.2942 |
| Open with a current mark | 15 | 149 | +$2.5281 |
| Open with the last reliable mark | 3 | 3 | −$0.5318 |
| **All** | **48** | **348** | **−$5.3919** |

All seven markets held to settlement lost money. Six were short the winning outcome. Short positions in three NBA point totals lost $5.60 combined. The largest was Zion Williamson scoring at least 20 points. The simulator received $1.35 for selling five contracts, then paid $5 at resolution.

The 18 open markets carried 61.12 units of gross inventory. The marked result can change materially as those markets resolve. The lowest sampled equity was −$8.80. The $10 loss stop never fired.

## Price moves after fills

| Horizon | Measurable fills | Signed mid move | Net markout after fees |
|---|---:|---:|---:|
| 1 second | 347 | −0.294¢ | +0.307¢ |
| 10 seconds | 345 | −0.365¢ | +0.231¢ |
| 60 seconds | 345 | −0.371¢ | +0.225¢ |

The average fill price beat the midpoint one minute later, even though the midpoint moved against the maker. The midpoint was not a guaranteed exit. Positions that later settled already showed a negative 60-second net markout of −0.432¢. Each partial fill gets equal weight here, while P&L depends on size and the actual exit or resolution. Markouts and fees must not be deducted from marked P&L again.

[Position ledger](positions.tsv) · [Design and assumptions](design.md)
