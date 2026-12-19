# Forward test · December 19, 2026

**The leading holdout result did not repeat.** Buying YES favorites at 90¢ or more went from +$5.66 on 500 closed entries to −$6.38 on 121. Another 182 entries remained open at cutoff. Requiring 25 units at both touches went from +$3.98 to −$4.08.

We kept the original holdout rankings fixed. This recording started at 11:36 p.m. Eastern on December 18 and ended at 3 a.m. on December 19. It contains 91,692,104 events with 48 reconnects. The directional tests used 784,715 minute rows. Existing markets can overlap earlier windows. Newly opened 15-minute contracts provide a cleaner check on the favorite result.

## Short contracts with verified payouts

We collected 176 binary contracts across twelve consecutive quarter hours from 04:45 to 07:45 UTC. All had public outcomes by 08:00 UTC. Polymarket contributed 96 contracts across twelve intervals. Kalshi contributed 80 across nine. Three Kalshi intervals had no eligible listings at the scheduled check. No missing interval was filled in retrospect.

For each rule, try the first qualifying quote at ten, five or one minute before scheduled expiry. A five-unit taker limit must still fill at the decision price or better after 250 ms. Fees are charged on the actual entry. Settle the full position at its published binary payout. Different rules can trade the same contract, so compare rows rather than summing them.

| Venue and rule | Trades | Wins | Fees | Net | Drawdown | Peak tied | Return on peak |
|---|---:|---:|---:|---:|---:|---:|---:|
| Kalshi · buy ≥90¢ | 22 | 21 | $0.205 | −$2.105 | $4.56 | $24.14 | −8.7% |
| Polymarket · buy ≥90¢ | 33 | 31 | $0.066 | −$4.001 | $8.25 | $33.27 | −12.0% |
| Kalshi · buy ≥95¢ | 21 | 21 | $0.108 | +$1.457 | $0 | $24.52 | +5.9% |
| Polymarket · buy ≥95¢ | 29 | 29 | $0.028 | +$1.977 | $0 | $34.54 | +5.7% |
| Kalshi · sell ≤10¢ | 14 | 14 | $0.150 | +$2.120 | $0 | $19.50 | +10.9% |
| Polymarket · sell ≤10¢ | 26 | 26 | $0.037 | +$1.618 | $0 | $29.60 | +5.5% |
| Kalshi · sell ≤5¢ | 10 | 10 | $0.057 | +$0.778 | $0 | $14.74 | +5.3% |
| Polymarket · sell ≤5¢ | 24 | 24 | $0.011 | +$1.094 | $0 | $29.60 | +5.3% |

The 90¢ rule won 52 of 55 trades. Three wrong outcomes on DOGE and ZEC outweighed the gains. The BTC/ETH subset matching the historical assets earned $0.41 on four Kalshi trades and $1.16 on six Polymarket trades. That small subset does not justify a claim about the wider market.

The 95¢ rule's 50 winning trades look attractive in isolation, but that threshold lost $14.96 on 411 earlier holdout closures. Selling 10¢ longshots also reversed sign after a $65.23 holdout loss. The winning short-contract slices had at most nine distinct winning time groups per venue. Even nine straight wins across nine groups give a corrected one-sided sign probability of about 0.28 across 141 comparisons. Neither outcome is robust.

[Every clock-matched entry](quarter-entries.tsv) · [Contract outcomes](quarter-contracts.tsv) · [Sixteen venue and asset slices with annualized returns](quarter-hours.tsv)

## What else repeated?

| Rule | Prior closed net | Fresh closed net | Fresh closed / filled |
|---|---:|---:|---:|
| Buy ≥90¢ | +$5.66 | −$6.38 | 121 / 303 |
| Buy ≥95¢ | −$14.96 | −$7.50 | 110 / 224 |
| Sell ≤10¢ | −$65.23 | +$16.75 | 119 / 834 |
| Favorite in last hour | −$43.86 | +$4.08 | 188 / 203 |
| Cross into a pregame sportsbook gap | −$4.41 | −$8.59 | 98 / 98 |

These broad tests use all eligible minutes. They differ from the scheduled crypto-only checks above. The $16.75 gain leaves 715 positions open, representing $3,461.43 in principal. The last-hour rule passed the cluster sign check in this period alone, but left $73.17 open, failed the earlier holdout and lost money under the downside test. A sign check measures winning frequency, not the size of the losses.

Across 416 gross within-venue episodes, 38 survived fees and displayed size. None survived 250 ms at both original limits. Of 897 cross-venue episodes, three survived fees and size. One matched for **$0.0011** conditional on common settlement. One would have left partial exposure. An extra cent per contract overwhelms the sole match.

[All 87 repeated rules](confirmation.tsv) · [Episode measurements](confirmation-episodes.tsv) · [Matched basket](confirmation-baskets.tsv)

## Audit trail

The [combined ledger](all-trials.tsv) contains 353 rows. The original 125 hypotheses have two periods each. We repeated 87 on the prospective tape, excluding the historical scenarios and reconstructed clock model. Sixteen overlapping clock-matched slices add the venue and asset breakdown. The combined correction conservatively counts 141 hypotheses and slices. The earlier [two-period ledger](ledger.tsv) preserves the original 125-way screen.

Closed net excludes unrealized positions. The downside column subtracts open principal, and the stress column also subtracts 1¢ per unit. None of the 87 repeated rules had positive stressed dollars. The short-contract slices are sensitivity checks, not additional models selected for trading. Their annualized dollar-time returns extrapolate a few minutes of collateral lockup and should not be treated as forecasts.

The recorder's built-in account and its risk stop are separate from these independent offline portfolios. The stop ended that account's quoting, while book recording continued through cutoff. No real orders, deposits or purchases were made.

[Catalog](README.md) · [Frozen protocol](protocol.md) · [Reproduction](reproduce.md)
