# Strategy sweep · December 18–19, 2026

**No robust edge emerged.** Buying 90¢ favorites led the holdout at +$5.66 on closed trades, with 262 positions still open. On the fresh recording it lost $6.38 on closed trades. The strongest apparent arbitrage offered 14¢ across five matched baskets before failed-leg costs. The sample does not justify risking money.

[Rankings and all 125 strategy pages](ranked.md) · [Fresh confirmation](forward.md) · [Full trial ledger](all-trials.tsv) · [Calibration curve](calibration/README.md) · [Basket measurements](baskets.md) · [Protocol](protocol.md)

## Best results on the later recording

| Rule | Closed / filled | Net on closed trades | Hit rate | Drawdown | Peak tied |
|---|---:|---:|---:|---:|---:|
| [Buy YES at 90¢ or more](ideas/favorite.md) | 500 / 762 | +$5.66 | 95.2% | $32.66 | $2,352.28 |
| [Same rule, 25 units on both sides](ideas/favorite__deep.md) | 453 / 686 | +$3.98 | 95.1% | $32.71 | $2,192.65 |
| [Polymarket favorites on either side](ideas/poly_favorite.md) | 2 / 400 | +$0.29 | 100% | $0.00 | $1,929.55 |

The rows overlap. Do not add them. The first rule had $1,257.90 in unresolved principal. One cent more per contract on just the 500 closed entries would turn +$5.66 into **−$19.34**. Raising the threshold to 95¢ lost $14.96 on 411 closures. [Selling longshots](ideas/short_longshot.md) won 93.8% of its 788 closed entries and still lost $65.23. For these bets, the size of the occasional loss mattered more than the win rate.

The [historical sample](calibration/README.md) covers 11,134 forecasts on 4,513 settled markets. The Kalshi candle scenario for 90¢ favorites returned +$25.75 on 367 holdout observations. With another cent of cost and its best day removed, that became −$1.75. The candles show no executable depth. Historical Polymarket prices have no paired quotes. Neither belongs in the execution rankings.

## Where the other ideas failed

- **Logical consistency.** Of 209 fee-positive, five-unit episodes, nine survived 250 ms and eight could use distinct legs. They offered a combined conditional $0.20. No strike-ladder trade survived. [Details](baskets.md)
- **Cross-venue.** Of 1,011 gross gaps, three matched at both original limits after fees, depth and latency. They offered a conditional $0.0634 in total. None survived one second. Twelve attempts could fill only part of the basket.
- **Order flow and price action.** Following [five-cent jumps](ideas/jump_follow.md) lost $8,120 on 10,205 completed trades. [Fading them](ideas/jump_fade.md) lost $6,882 on 10,773. These unconstrained portfolios are execution diagnostics. They show the cost of repeatedly crossing the spread.
- **External estimates.** [Pregame consensus](ideas/take_sports.md) lost $4.41 on 42 closed trades. [Weather](ideas/take_weather.md) lost $3.96 on 43 and [CPI](ideas/take_inflation.md) lost $5.81 on 29. The [in-game score model](../../docs/ingame.md) uses reconstructed timestamps. Its results are exploratory.

## How the search stopped

The six-hour recording was development and the following 135-minute recording was holdout. They cover the same Friday and share some events. Both were previously reviewed for market making. No thresholds were tuned on the later recording for this sweep.

The search included 54 initial directional or settlement rules, eight one-sided lead and convergence tests, 22 basket rules, one book diagnostic, four follow-ups and 36 historical scenarios. Only buying 90¢ and 95¢ YES favorites qualified for the two training-selected filters. Neither filter left a positive result after outstanding principal on the earlier recording. That eliminated all third-round venue splits. No executable rule passed the full economic and event-cluster checks after a 125-way correction.

The [prospective test](forward.md) used another 3 hours and 24 minutes of books. On 176 newly listed crypto contracts with verified outcomes, the time-matched 90¢ strategy lost $6.11 across both venues. None of the 87 repeated rules cleared the conservative cost test. [Methods, exclusions and reproduction](reproduce.md)
