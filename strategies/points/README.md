# Stale NBA player-points offers

**Do not run this strategy live.** In the December holdout, zero of 2,385 qualifying scoring updates had an observed purchase price that cleared the required 3¢ after fees. There were no modeled fills and no return to estimate.

The hypothesis was that a player could clear several point thresholds with one basket while some sellers left old offers on the less active contracts. We tested whether those offers remained cheap long enough for a retail trader using a public feed. The study covers player thresholds only. It does not measure sub-second opportunities or predict who will win a game.

## Where the opportunities disappeared

| Stage | Nov 23–30 setup | Dec 1–27 holdout |
| --- | ---: | ---: |
| Games matched | 55 | 175 |
| Individual markets matched by rule | 3,145 | 10,006 |
| Levels reached with a two-point buffer and another scoring update | 729 | 2,385 |
| Already closed at decision time | 173 | 558 |
| Missing exact decision minute | 161 | 507 |
| Recorded ask of $1, with no cheaper offer | 395 | 1,317 |
| Ask below $1 | 0 | 3 |
| Cleared the 3¢ net hurdle | 0 | 0 |

The three sub-dollar offers were 97¢ once and 99¢ twice. At 97¢, a one-contract taker fee of $0.0021 leaves **$0.0279** if the final payout is $1. Even granting instant execution of all three at those prices and a full payout on each, the total after fees would have been **$0.0465**. This is a hypothetical ceiling on those three observations. The protocol rejects them before checking for a fill.

The 507 missing minutes are unknown. No last-price carry or later offer was used in their place. A recorded $1 boundary also does not establish resting volume. No candidate reached the delayed recheck or the subsequent trade test. The holdout contains 174 games with at least one signal, and multiple thresholds within one game are correlated.

## Timing and sources

- [Protocol](protocol.md) and [signal tests](test_reaction.py). The decision is the first UTC minute boundary at least two minutes after the buffered milestone. We confirmed the tally with another scoring play before the decision and stopped generating signals after any scoring clock or score discrepancy.
- [ESPN play-by-play archived by hoopR](https://github.com/sportsdataverse/hoopR-nba-data/tree/main/nba/pbp/parquet) gives play timestamps. Archived records may include later edits. A timestamp cannot establish when a public client first received a play or who received credit in the initial scoring feed.
- [Kalshi public data](https://docs.kalshi.com/) supplies the market rules, trading window, fee terms and minute bid and ask closes. The [series](https://external-api.kalshi.com/trade-api/v2/series/KXNBAPTS) used standard quadratic fees. [Execution tests](test_study.py) cover the one-minute delay, later price, print evidence and corrected payouts.

[Setup ledger](setup.csv) · [Holdout ledger](holdout.csv) · [Holdout counts](holdout.json) · [Offline checks](test_report.py)

## Reproduce

Run from the repository root. The first command uses only the checked-in ledgers and fixtures. The next two make public requests and need local disk space. The exchange’s recent-data cutoff rolls forward, so later attempts may require historical archive endpoints.

```bash
uv run --project research --frozen pytest -q research/points
cd research
uv run --frozen --with duckdb==2.0.1 python -m points.study ../captures/points setup ../strategies/points
uv run --frozen --with duckdb==2.0.1 python -m points.study ../captures/points holdout ../strategies/points
```
