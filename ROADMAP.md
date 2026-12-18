# Prediction market research roadmap

Goal: measure whether passive quotes could earn positive returns after fees, adverse selection and inventory risk. This repository is for data collection and offline experiments only. No account credentials, signing, order routes or live trading.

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
