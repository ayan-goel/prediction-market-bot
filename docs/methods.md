# How the pilot works

## Coverage and recovery

- Kalshi uses paginated open markets excluding multi-event and RFQ contracts. The daily set includes singles with positive trailing 24-hour volume. The [order book](https://docs.kalshi.com/websockets/orderbook-updates) and [public trade](https://docs.kalshi.com/websockets/public-trades) subscriptions share a socket per 1,000 tickers. A NO bid maps to a complementary YES offer. Sequence checks apply per subscription.
- Polymarket uses [keyset pagination](https://docs.polymarket.com/api-reference/markets/list-markets-keyset-pagination) across active, open, order-accepting binary books. The [market channel](https://docs.polymarket.com/api-reference/wss/market) subscribes to one outcome per binary pair to avoid double counting, with up to 500 tokens per socket. Updates replace absolute size, and zero removes the level. Replay tracks publisher epochs and token sequences where available.
- On a disconnect or detected discontinuity, the entire affected group loses its quotes and book state. A new subscription obtains replacement snapshots. Missing trades are not backfilled. Snapshot counts, affected market gaps and socket restarts are distinct measures.
- Every 15 minutes the wrapper checks the newest four Kalshi pages and 20 Polymarket pages. Every sixth check revisits the full catalogs. Refresh time adds to this cadence. Appended rows can receive data immediately after subscription but are excluded from daily scoring and quoting. The first census fixes cohort membership, displayed minimum sizes, expiry estimates and fee parameters. Short-lived listings can be missed.

## Strategy and controls

The [same engine](../src/pilot.cpp) runs live and in replay. It warms up for three minutes, then re-ranks every five minutes using only observations received so far. It selects up to 20 markets with at least six eligible ten-second samples and five prints. The score discounts half the median spread by peak maker fees and adverse signed 60-second moves. It favors frequent prints and turnover relative to depth. No quotes are opened within an hour of estimated expiry. For Kalshi the earlier of expected expiration and close is used. Polymarket uses the listed end date. These dates can precede actual event resolution.

The default fair value is the imbalance-weighted microprice, skewed by 0.2¢ per unit of inventory. The pluggable `FairValue` function accepts optional reference and hedge inputs for later research. The strategy joins existing prices only with at least 0.25¢ expected margin beyond maker fees. A 4¢ midpoint shock from the current one-second anchor pauses quotes for 30 seconds. Once holding inventory it seeks a passive exit. Partial inventory below minimum size can remain open.

Virtual orders have 250 ms entry and cancellation delay. Displayed size on arrival sits ahead. Opposing prints deplete that queue, cancellations grant no priority, and a print through the limit clears the queue. Trades older than two seconds on receipt or more than a second ahead of the local clock cannot fill. This model can miss executions or overstate them when prints and book changes arrive out of order. It omits hidden size, market impact, inventory funding and forced liquidation.

Five-unit quotes reserve up to ten contracts per market and 100 across the portfolio, including pending cancellations. A $10 marked loss halts quoting for the rest of the run. Treat a run as one risk day. Restarting creates a fresh virtual account. Longs mark to bid, shorts to ask. When a feed drops, the engine clears virtual orders, retains the position and freezes its last reliable exit mark. A one-sided or crossed book cannot create a new loss. A valid replacement book or a verified payout can. Quotes also expire on 30 seconds of book inactivity. The held_mark column flags positions still carrying a previous valuation. A halt cancels virtual orders and leaves inventory marked.

## Settlement and feed recovery

Run through `research/session.py` to enable automatic resolution checks. Roughly once a minute the wrapper starts a public verifier for positions with nonzero inventory. It requires a finalized Kalshi binary result matching its dollar payout, or a resolved Polymarket event with a matching CLOB condition, exact token ID, complementary binary prices and consistent winner flags. The verifier receives no exchange credentials. Missing, disputed and scalar outcomes remain marked. The wrapper may defer checks during a catalog refresh.

The recorder consumes complete `verified.tsv` lines at health checkpoints and on exit. It credits signed inventory times the binary payout to cash, clears the position and ignores later activity for the resolved market. Native tapes preserve the time the engine saw each result. Do not add historical outcomes to these replays when checking live parity. The first pilot's regression fixture uses all 38 rows and 16 verified outcomes in [the December 18 report](../reports/2026-12-18).

For an older recording, `--outcomes FILE` on the simulator accepts tab-separated manifest ID, resolution time in UTC microseconds, binary payout and public source URL, with no header. This reconstructs results at their published times. It does not reproduce lookup delays. The input must come from the public verifier and refer to this manifest. Use `research/audit.py RUN CUTOFF_US RUN/verified.tsv` to independently sum fills, charges and payouts. A result arriving between the last check and the cutoff can still change the post-run reconciliation.

The sockets use TCP keepalive, WebSocket heartbeats, a 65-second idle timeout and staggered reconnects. A disconnected shard must receive replacement snapshots before it can quote. Hard disconnects and lost trades remain possible.

## Fees and outcomes

The [Kalshi schedule](https://kalshi.com/docs/kalshi-fee-schedule.pdf) and public series metadata determine maker fees. Standard singles have zero maker fees. Series with maker fees apply 0.0175 × multiplier × quantity × price × (1 − price). The engine rounds the fee up to a microdollar and aligns the signed balance change to $0.0001 per [direct-member rules](https://docs.kalshi.com/getting_started/fee_rounding). It conservatively omits partial-fill rounding refunds. Unknown series are excluded. Event-specific overrides and mid-session changes are not modeled. [Polymarket makers](https://docs.polymarket.com/trading/fees) pay zero fees. Taker rates are metadata only. The strategy never crosses, and assumes no rebates or incentives.

## Analyze and replay

```bash
uv run --project research --frozen research/analysis.py captures/run captures/results
build/simulate captures/run captures/replay
uv run --project research --frozen research/sweep.py "$PWD/build/simulate" captures/run captures/grid \
  --latency-ms 250 500 --edge-c 0.25 0.5 --skew-c 0.2
```

[Analysis](../research/analysis.py) streams the gzip TSV tape and reads native summaries. The tape columns are receipt microseconds, zero-based manifest index, event kind, exchange microseconds for prints, then signed price and size pairs in millionths. Positive prices are bids or taker buys. Negative prices are asks or taker sells. S replaces the book, D changes size, U sets absolute size, T is a trade, G invalidates the book, X halts quoting, Y and N record verified payouts and E marks completion. For payouts the exchange column holds the public resolution timestamp and replay uses local receipt order. The receipt clock is monotonic anchored to UTC. Use `events(path)` for raw events and `fills(path)` for virtual executions with market IDs. Replay requires a clean end marker.

- `stats.tsv` and `fills.tsv` contain native per-market results and virtual fills. Cash includes fees. Marked P&L includes open positions. Do not subtract fees or post-fill moves twice.
- `scores.tsv` contains every market. `candidates.tsv` shows the highest 50 scores. `inventory.tsv` covers every filled market. `summary.json` and `paper.png` give venue and portfolio results. `results.tsv` compares sweep runs on identical events.
- Spread is the lower median of eligible ten-second samples. Smaller-side touch depth uses 16 logarithmic bins per doubling. Frequency counts all observed trades per hour. A proxy assumes a touch fill for each qualifying opposing print, ignoring queue position. A separate measure uses only simulated fills. Both report signed midpoint changes and fee-adjusted future midpoint minus fill price, with signs reversed for sells, at 1, 10 and 60 seconds. Missing horizons and intervals crossing gaps are omitted. Means weight each observation equally.
- The research ranking requires 50% eligible coverage, at least 30 completed 60-second proxy observations and depth of five or more. It takes the smaller 10- and 60-second net proxy markout capped at half the median spread, then weights for frequency, turnover, sample count, coverage and gaps. This screen uses the completed window. It cannot serve as an out-of-sample performance estimate. Test candidates on new days before drawing conclusions.

The original [small public sample workflow](../reports/legacy.md) remains available with `record_rest`, `scan` and `backtest`. Those tools use a separate JSON tape and illustrative fees.

### Policy comparison protocol

The original recording's first three hours are the development sample. The final three hours start with visible books but no positions, rolling measurements or outstanding orders. The first pilot was already reviewed, so reserve a new recording for independent testing. Use the same five-unit order size, 250 ms latency, venue fees and full displayed FIFO queue for every comparison.

The corrected baseline retains the original score. Flow ranking estimates how much opposing volume reached the touch relative to depth plus order size. The protected version discounts each side by its adverse 10-second move, shrunk by ten neutral observations. Inventory adds up to two cents of extra exit skew as positions age. After those variants underperformed in development, a final selective rule requires both sides to have at least three completed ten-second observations, at least five completed 60-second observations, and mean absolute 60-second movement smaller than the historical half-spread. Avoid opening into a spread wider than twice its median. Keep exits available.

The selective rule was frozen before evaluating its holdout results. Use `--policy baseline`, `flow`, `protected`, `inventory` or `selective` at the end of the record or simulate command. The corrected baseline is the default. Use `--fixed` with the Python wrapper to keep the universe unchanged while still checking outcomes. The splitter copies only visible book levels across the boundary. Both runs start flat.

```bash
build/split captures/run captures/early captures/late "$CUT_US"
build/simulate captures/late captures/control --policy baseline
build/simulate captures/late captures/candidate --policy selective
```
