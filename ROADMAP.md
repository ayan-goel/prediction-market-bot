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
