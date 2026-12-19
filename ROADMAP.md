# Prediction market research roadmap

Goal: measure whether passive quotes could earn positive returns after fees, adverse selection and inventory risk. The only authenticated operation is the market-data WebSocket handshake. All execution is virtual.

## First milestone

1. Retire the Coinbase tree on a branch, keeping its history. Establish a C++20/CMake build and a versioned compressed event log. Round-trip captured levels and reject malformed or truncated input.
2. Record selected binary markets. Kalshi requires authentication for WebSockets, so poll public full-depth books and page through public trades. Use the Polymarket public market channel for full snapshots, changes and prints. Verify with live public data and deterministic fixtures. Preserve receipt order and distinguish gaps from silence.
3. Replay the log into a spread scanner. Rank two-sided markets by typical spread, displayed depth and observed trading volume. Publish a timed sample with market identifiers, coverage and caveats.
4. Add an offline strategy interface and paper simulator. Test latency, volume ahead, partial fills, fees, position limits, daily drawdown and a latched kill switch. Keep execution disabled.
5. Run the full suite before each push and integrate on main after verification.

## Evidence required beyond this milestone

- Validate data over multiple days, expiries and disconnects. Check stale markets and estimate how many changes snapshot sampling misses. Track effective sample size and selection bias.
- Add timestamped reference inputs for sportsbooks, CME and weather forecasts. Align release times and resolution rules before testing a signal. Pull hypothetical quotes around news and stale inputs.
- Match equivalent Kalshi and Polymarket contracts by hand first. Model hedging delays, partial fills, leg risk, collateral and resolution disputes. Screen less active wide markets separately.
- Calibrate queue and cancellation assumptions, historical fee schedules, tick rules and settlement. Compare markouts and net P&L against a passive baseline on held-out days with conservative latency and stress tests. Reject strategies whose returns disappear under these assumptions.

No launch is planned. Positive simulated P&L alone cannot establish a tradable edge.

## Second milestone · broad feeds and live paper trading

1. Freeze a daily manifest of open, active Kalshi single contracts and Polymarket binary markets. Keep later additions visible in a separate cohort. Collect fee parameters and expiry times from public reference data.
2. Authenticate only the Kalshi market WebSocket. Verify RSA-PSS and Ed25519 signing offline. Shard public books and trades, recover snapshots after gaps, and bound disk usage. Never send an exchange order.
3. Use the same C++ engine for live virtual quotes and historical playback. Warm up with observed liquidity, rank on data available at decision time, simulate FIFO depletion and delayed quote changes, charge maker fees and enforce inventory, loss, volatility and expiry controls.
4. Use Python for daily liquidity and markout rankings, per-market and aggregate P&L, charts and CLI parameter sweeps. Compare simulated fills with trade-based proxies and report missing follow-up observations.
5. Verify with offline tests and short live captures before the bounded six-hour run. Publish aggregate results, retaining no credentials or account data.

## Third milestone · external pricing

1. Check no-cost public feeds and event definitions. Match both the contract and the side. Reject stale, incomplete or ambiguous quotes.
2. Collect timestamped references separately from the existing pilot. Remove sportsbook margin on paired prices, model economic thresholds from matching instruments and test a weather forecast where location and date match.
3. Expose optional reference pricing to the same C++ paper engine and simulator. Require a fresh reference while in external mode. Keep the default pilot unchanged.
4. Test deviations and forward midpoint moves against the reference known at the time, with gaps and coverage reported by source. Keep model assumptions separate from measured returns.
5. Shorten the README, put methodology in docs and verify both test suites before pushing.

## Fourth milestone · risk, execution quality and replication

1. Reproduce the six-hour pilot's raw and reconciled P&L from its ledger. Add verified payout events to the live and replay engines. Record receipt times so corrections never inform past decisions. Verify the identical cutoff against the independent Python calculation.
2. Hold the previous trustworthy exit mark through data loss, immediately invalidate virtual orders and wait for a replacement snapshot. Preserve risk exposure until verified settlement. Reduce unnecessary reconnects and report remaining blind periods.
3. Precommit a paired historical comparison. Use the first three hours for development and final three hours as a separate chronological evaluation with fresh inventory and no retained orders. Select the first 1,000 markets by starting volume per venue plus the reference study cohort, without looking at fills. Compare original, corrected accounting, execution-aware ranking, and protection against adverse flow with the same fees, queue and delays. Test external pricing separately on matched coverage. The old window was already reviewed, so the next recording is the independent test.
4. Freeze the new policy before a separate paper run of at least two hours. Compare strategies on identical data and public settlement evidence. Report fees, inventory, missing marks, signed post-fill moves, feed interruptions and any limits to the evidence. No paid sources or exchange order calls.

## Fifth milestone · strategy sweep

Use the [frozen idea list and validation plan](reports/strategy-sweep/protocol.md). Start with settled calibration, then executable consistency and cross-venue gaps. Reuse the same observations to evaluate direction, flow, passive execution and external prices. Publish failed hypotheses alongside candidates, distinguishing calibration from executable results.

## Sixth milestone · weather forecasts versus daily high markets

1. Freeze the universe, decision time and verification rules. The historical market contract controls settlement. Use only contracts explicitly referencing NWS daily climate reports in the primary study. Keep any later Weather Company markets separate.
2. Collect archived, timestamped forecasts for the exact weather stations and public settled quotes and outcomes. Retain source, publication or conservative availability bound, decision and settlement clocks. Audit historical depth coverage separately.
3. Estimate bucket probabilities from forecast errors on training dates only. Compare with quoted prices and a market-only control. Simulate collateralized, fee-inclusive trades and measure how liquidity changes the answer.
4. Hold the last month out. Count all trials and adjust for selection and date-level dependence. If a candidate passes all gates, freeze it and run independent multi-day paper confirmation. Otherwise stop and report the failure without live orders.
