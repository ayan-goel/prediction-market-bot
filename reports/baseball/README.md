# Can recent MLB results improve on Kalshi’s pregame price?

**No demonstrated edge.** On 747 held-out games, Kalshi’s midpoint predicted the winner slightly better than the model. The 217 simulated trades lost **$20.74 after fees**. The result falls short of the [criteria set before scoring](protocol.md), so it does not justify a larger training run.

## The test

Thirty minutes before each scheduled first pitch, the model estimated the home team’s win probability. It started with the midpoint of Kalshi’s home-team bid and ask. A ridge logistic regression learned how much to adjust that probability using differences between the teams’ recent win rates, runs scored and runs allowed.

We fit the model once on 1,424 games settled before August 1, 2026. The coefficients and feature scaling stayed fixed through September 27, the end of the regular season. Rolling team statistics continued to update using only earlier dates and results already settled at decision time.

| Forecast error on the same 747 games | Kalshi midpoint | Model |
| --- | ---: | ---: |
| Brier score | 0.23728 | 0.23790 |
| Log loss | 0.66695 | 0.66834 |

Lower is better for both measures. The model’s average squared error was 0.00062 higher. Its 95% interval for the difference ran from −0.00077 to +0.00212. The sample leaves room for a small improvement or deterioration.

## Where the money went

The model picked a side in 220 games where its forecast suggested a profit after crossing the spread and paying taker fees. Three failed the next-minute price check. Of the 217 remaining five-contract positions, 93 won.

| Same 1,085 contracts, held to settlement | Paper P&L |
| --- | ---: |
| At the midpoint, for comparison only | +$2.95 |
| At the quoted buying price | −$2.50 |
| After $18.24 in taker fees | **−$20.74** |
| After another 1¢ of cost per contract | −$31.59 |

The spread alone cost $5.45 relative to the midpoint. The midpoint row keeps the selected contracts fixed and illustrates the cost of crossing. It was never assumed to be available for execution.

The 95% interval for total net P&L was **−$93.06 to +$50.94**. Both intervals use 10,000 resamples of the 58 test dates, keeping all games on each date together. This describes variability within one stretch of a season. The archived quotes cannot establish that five contracts were available after the delay.

## Coverage and limitations

Of 2,430 final schedule rows, two represented the same suspended game and 66 more had no exact home ticker. That left 2,362 verified games. Before August, 26 lacked a usable quote, 152 more lacked enough history and five results were still pending at the cutoff. In August and September, eight of 755 verified games lacked a valid decision quote.

Archived event terms overrode the series multiplier on 668 test games. All 747 had an effective taker coefficient of 0.07. Applying the discounted series rate across the board would understate fees.

The next useful test would use time-stamped starting pitcher and lineup announcements, with a fresh holdout. Using the actual lineup from a final box score would risk giving the model information unavailable at decision time.

[Data sources and reproduction](data.md) · [Verified games](games.tsv) · [Holdout predictions and trades](decisions.tsv) · [Fitted parameters and results](summary.json) · [Python implementation](../../research/baseball)
