# Replication protocol

## Historical comparison

Take the first 1,000 markets per venue from the December 18 starting manifest, sorted by that venue's volume at discovery. Add the entire 1,667-market reference study cohort and deduplicate. The resulting 3,542 markets account for 130,358,033 original events. This is an activity-biased subset. Do not compare its P&L directly with the six-hour full-universe total.

Use 2:30–5:30 p.m. Eastern for development and 5:30–8:30 p.m. for temporal validation. The split carries the current books into the second window. It discards inventory, pending orders, markouts and ranking history. The broader pilot was reviewed before this comparison, so only the new live recording is independent.

The [historical table](historical.tsv) records every run. Each uses 250 ms entry and cancel delays, five-unit quotes, the same displayed FIFO queue, real maker schedules and a $10 loss stop. A zero fee can be genuine on maker-free series. The columns ending in `_c` count cents. A negative signed move means the midpoint moved against a hypothetical maker. Net markout compares the actual simulated fill with that later midpoint after fees. Each partial execution has equal weight.

- **Old** uses commit `01f41be` and the original worst-case missing-side mark. Its raw P&L can be far below the result after checking settlements.
- **Baseline** includes the accounting and stale-book fixes. The remaining rows build on these changes. Their Kalshi outcomes use verified publication times. The audit separately reconciles Polymarket outcomes available at each cutoff. Only the new pilot records actual lookup delays.
- **Flow** ranks by recent queue depletion. **Protected** also increases the margin required on a side with adverse ten-second moves. **Inventory** adds exit skew as a position ages.
- **Selective** requires prints on both sides and recent movement below the half-spread. The rule was defined after seeing development losses and before evaluating this rule on validation. The development results informed the design, so they overstate its evidentiary value.
- **External** uses references from the original experiment. Expired or unavailable inputs exclude that market. The flow and selective variants use the same reference history.

## Independent recording

The new session uses an independently discovered, fixed universe with positive time to expiry beyond the one-hour buffer, known maker fees and minimum order size no larger than five. Include the 2,500 highest-volume eligible markets per venue, then add eligible sports markets from the current and next two Eastern dates, December CPI and December 19 New York high temperature contracts. The frozen list has 4,386 Kalshi and 7,829 Polymarket IDs. It favors likely fills and limits disk use. New listings are excluded.

The live policy is selective. Replay the identical events using the old policy, the corrected baseline and the selective rule. For old-code compatibility, the archive adapter accepts new Y and N records but omits them from the old policy, which has no outcome handler. Compare independently reconciled results, including open inventory, and check replay against live fills and state. Use separate simulations to compare original single-slate external pricing with wider coverage. Hold the quote policy constant when comparing coverage.

An independent window is still one observation. Different game schedules, fee categories and market activity can dominate the result. The bot has no live order path.

## Accounting check

The [position ledger](positions.tsv) keeps the last post-fill cash and signed position before applying any payout. For each verified binary result, multiply that position by its payout and add the cash. A position of −5 at a payout of $1 costs $5. Fees are already in cash. The seven public results used by the engine are linked in the ledger. The status `held` flags an open position whose latest reliable mark was retained while the book was stale or incomplete.

The first pilot regression test uses its original 38 filled markets and 16 published outcomes. It reproduces the uncorrected loss of $14.9077 and the reconciled gain of $2.9323 from the same fills. That verifies the accounting change. It does not mean the revised policy would have earned $2.9323.

The new pilot avoided new entries inside one hour of estimated expiry. A game's actual resolution can come earlier. Five of the seven settled positions had their last fill less than an hour before the actual close. This was determined after the run from published close times. The original estimates governed trading.

The new run used 21 initial sockets for a smaller fixed cohort. The original six-hour capture started with 242 and added groups over time. TCP keepalives, protocol heartbeats, a longer idle tolerance and staggered retries were introduced together. The absence of reconnects in the new window does not isolate any one change or prove that the feed contained every execution.
