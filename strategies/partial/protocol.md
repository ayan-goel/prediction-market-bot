# Partial-information test

Fixed December 29, 2026 after reviewing settlement terms, timestamps and example source records, before examining price histories. This is a retrospective split. The setup window uses November 24–30 closing dates in Eastern time. December 1–28 closes are the holdout. One unit per signal, no live orders. Missing data stays missing.

## Signals

- **AAA.** The weekly and daily contracts each settle on one specified date's US regular average. Neither settles on a running weekly average. At 7 p.m. Eastern before the target date, take the last settled daily price plus the mean change over the three latest days. Use the trailing 28 changes for the standard deviation, floored at half a cent per gallon. Require all 29 daily readings to have settled before the decision. Use a normal distribution with the price rounded to four decimals. Score both series separately. Do not add returns on overlapping dates.
- **Same-day gas pair.** At that same decision, buy YES at a lower or equal strike in one series and NO at a higher or equal strike in the other, only for identical AAA observation dates and terms. Demand at least 3¢ guaranteed by the binary payoff floor after both taker fees. Both legs must independently survive the checks below. This is not an atomic execution.
- **TSA.** At 7 p.m. Eastern Sunday, sum the current week's daily counts already settled in KXTSAD. Require at least five. For each unpublished day use the median for that weekday over the four preceding weeks, using at least two settled observations. Divide by seven and use a normal error of 200,000 passengers per missing day divided by seven, treating missing-day errors as correlated. Allow for rounding to a whole passenger. This is a forecast of the weekly release. Revisions or an omitted day can change the actual calculation.
- **Movies.** At 9 a.m. Eastern on the settlement date, use only the last available English Wikipedia revision as of 8:45 a.m. for the matching film, with explicit Rotten Tomatoes critic percentage and sample size of at least 30. No live transclusions or current scores. Use a normal error of four rating points and whole-point rounding. A dated quotation can itself be stale. Ground truth is the exchange payout from the 10 a.m. All Critics reading.

## Execution hurdle

Use an interior, uncrossed two-sided minute close no more than five minutes old, and current open contracts only. Price YES at ask and NO at one minus bid. Require at least 5¢ modeled advantage after direct-member taker fees. Select the largest net edge per event, breaking ties by ticker. The fee is 0.07 × price × (1 − price), rounded up to $0.0001. Check series fee history and event overrides. No targeting based on final volume, settlements, later prices or depth.

Require a new two-sided quote at the exact next-minute close, no worse than the original limit. Then require a non-block trade of at least one unit on the correct taker side at that price or better during the next five minutes. Charge the original limit and fee. Keep delayed-quote and print results separate. Prints do not prove displayed depth, so never label these as actual executions. If historical depth is unavailable, any positive result still requires forward size validation.

Do not pursue a direction unless at least ten distinct holdout dates show supported signals, the full result and a one-cent-per-contract stress are positive, and the lower 95% date-resampled net bound exceeds zero. Smaller samples are inconclusive, with no deployment. No optimization on the test dates.
