# Logical and cross-venue gaps

The later tape contained 132.5 million events. Every relevant change was processed in receipt order. A gross episode begins when a basket costs less than its payout floor. A separate episode clock runs only while all fees are covered and the weakest leg displays at least five units. A fluctuating fee or size condition can split one large episode into several smaller ones.

| Holdout measure | Within one venue | Between venues |
|---|---:|---:|
| Mapped baskets, including both directions | 7,514 | 1,294 |
| Ever simultaneously quoted | 5,997 | 1,286 |
| Simultaneously quoted basket-hours | 3,541.45 | 1,136.81 |
| Gross episodes | 2,416 | 1,011 |
| Positive after fees, any depth | 552 | 24 |
| Positive after fees at size five | 209 | 24 |
| Mean duration at that size | 81 ms | 162 ms |
| Maximum net gap at that size | 52.986¢ | 3.466¢ |
| All limits still fillable at 250 ms | 9 | 3 |
| Partial matches at 250 ms | 100 | 12 |
| Matched after excluding shared-leg conflicts | 8 | 3 |
| Of those, still available at one second | 4 | 0 |
| Minimum bottleneck depth among matched baskets | 20 | 50 |
| Gross value on matched baskets | $0.9000 | $0.3850 |
| Fees on those baskets | $0.6979 | $0.3216 |
| Conditional net | $0.2021 | $0.0634 |
| With another cent per leg per contract | −$0.5979 | −$0.2366 |

The within-venue fills were all opposite game winners. [Buying both YES sides](ideas/logic_sides_below.md) produced $0.1423 on five baskets. [Buying both NO sides](ideas/logic_sides_above.md) produced $0.0598 on three. The 22 full-depth totals-ladder episodes averaged about 3 ms. Neither those nor the 14 spread-ladder episodes survived. The complete weather partition never had all sides simultaneously usable. There was no same-instrument cross observed in the eligible books.

The three cross-venue matches involved only two college games. The greatest loss of principal from a missing hedge leg in one of them could have been $4.78. That exceeds the value of all three matches combined. The 100% matched-basket win rate is mechanical under the shared grading assumption. It says nothing about the probability of both legs filling. The calculations leave partial attempts outside matched P&L and show them explicitly because there is no atomic execution between venues.

The earlier recording had 97 matched within-venue baskets worth $5.50 and 604 cross-venue baskets worth $15.85 after modeled fees. Those figures also assume normal common settlement. The windows differ in length, contracts, activity and number of games in progress. Neither window established a riskless return.

[Holdout episodes](holdout-episodes.tsv) · [Holdout matches](holdout-baskets.tsv) · [Earlier episodes](train-episodes.tsv) · [Earlier matches](train-baskets.tsv) · [Within-venue rules](../../docs/logic.md) · [Cross-venue rules](../../docs/cross.md)

Episode durations count overlap separately and include observed portions of right-censored intervals. Counts are per direction and basket, not unique news events. One instrument may appear in multiple hypotheses. Within each rule a filled leg cannot be committed a second time. Scenario totals sum independent tests and are not a single executable portfolio. A five-unit two-leg trade ties up the sum of both outlays plus fees until the latest estimated release. Timing uses the earlier of each mapped cutoff and its applicable market limit. A reviewed sports pair can extend at most one hour past the Polymarket scheduled start. Book changes in a shared timestamp are processed before simulated arrivals.
