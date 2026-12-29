# NBA availability

**No improvement over the market.** After adding injury reports, recent rotations, rest and price movement, both models had higher forecast error than the 6 p.m. Kalshi midpoint in each held-out period. No change to live probabilities or sizing is warranted.

**Research decision.** Stop fitting more variants of major-league pregame winner models from the same public data. The richer inputs did not improve the existing price on either holdout, before any trading cost. Reopen this direction only with independent evidence that a usable source publishes information before the market absorbs it. The [in-game stale offer study](../../points) separately tests a concrete timing hypothesis.

## Evening backtest

Brier score is the mean squared error of a home win probability. Lower is better. Both corrections start with the 6 p.m. midpoint. They were fitted on 669 games from November 2025 through February 2026, then frozen. All times are Eastern.

| Forecast | Mar 1–Apr 12, 2026 · 284 games | Nov 1–Dec 27, 2026 · 294 games | All 578 |
| --- | ---: | ---: | ---: |
| Kalshi at 6 p.m. | .14348 | .21376 | .17923 |
| Plus availability, form, rest and travel | .14558 | .21421 | .18049 |
| Plus those features and the 4–6 p.m. move | .14560 | .21420 | .18049 |
| DraftKings pregame close, normalized | .14496 | .21204 | .17908 |
| Kalshi final pregame midpoint | .14309 | .21134 | .17780 |

The injury model’s excess error over the same-time price was +.00126. Its 95% interval was −.00045 to +.00301, resampling the 92 game dates 10,000 times. Against Kalshi’s later price, excess error was +.00269 with an interval of +.00018 to +.00514. The later prices are benchmarks only. No hypothetical fill or P&L is inferred.

## Margin model and timing audit

A separate ridge regression trained on 1,917 earlier games estimated the home scoring margin without price inputs. Only 73 multi-book close snapshots met the original test of a timestamp strictly before the ESPN scheduled start. The model missed by 9.75 points versus 9.88 for the spread, an inconclusive difference of −0.14 points with a 95% interval from −0.93 to +0.73.

Most remaining snapshots followed the scheduled start by seconds. A **post-hoc sensitivity check** used the first recorded opening jump ball in the play-by-play. It required the quote to precede the odds provider’s start time and to precede the recorded jump by at least five minutes. The sample expanded to 927 games on 147 dates. Mean absolute error was **11.32 points for the model versus 10.73 for the closing spread**. The difference was +0.60 points with a 95% interval from +0.32 to +0.87. The play log is a timing check, never a feature. The expanded sample overlaps the original check.

## What was known

- [Official injury bulletins](https://official.nba.com/) were checked by date, matchup and team. The 509 dated reports produced 3,165 eligible game records. The PDF label must be no later than 5:40 p.m., and file creation no later than 5:45 p.m. Neither establishes the exact time a subscriber first received it. No report was reconstructed from a final lineup.
- [hoopR’s archived ESPN box scores](https://github.com/sportsdataverse/hoopR-nba-data/tree/main/nba) supply minutes, starts and scoring from up to ten **prior** team games, with a minimum of eight. Missing minutes, starts and points are weighted by reported availability. Rest is capped at five days. A venue change is a travel proxy. Names are matched within team and game after punctuation and accent normalization. Mismatched names can understate absences.
- [Kalshi candles](https://docs.kalshi.com/) must have two valid sides and be no more than ten minutes old at their checkpoint. The last checkpoint is a minute before scheduled tip. Settled payouts must agree with the game result. The ESPN odds archive supplies the non-live DraftKings close. The multi-book spread requires at least three books. Historical sources may be revised.

[Protocol](protocol.md) · [Feature extract](games.csv) · [Held-out predictions](predictions.csv) · [Paired results](evaluation.json) · [Jump-ball audit](jump.csv)

## Reproduction

Recompute the modeled results offline from the repository root with the checked-in feature file.

```bash
(cd research && uv run --frozen python -m forward.nba.evening ../strategies/forward/nba/games.csv ../strategies/forward/nba)
uv run --project research --frozen pytest -q research/forward/nba
```

For a public-source rebuild, use a fresh local cache. The acquisition and PDF steps require extra analysis libraries only. Archive retention, provider revisions or changes to the historical cutoff can change coverage.

```bash
cd research
out=../strategies/forward/nba
raw=../captures/nba
uv run --frozen --with duckdb==2.0.1 python -m forward.nba.history "$raw"
uv run --frozen python -m forward.nba.earlier "$raw"
uv run --frozen --with duckdb==2.0.1 --with pypdf==7.4.2 python -m forward.nba.features "$raw" "$out/games.csv"
uv run --frozen python -m forward.nba.evening "$out/games.csv" "$out"
uv run --frozen --with duckdb==2.0.1 python -m forward.nba.jump "$raw" "$out"
```

## Separate forward baseline

[The live model](model.py) still applies a bounded availability adjustment to ESPN’s projection using a provisional depth chart. This is a separate experiment from correcting an exchange midpoint. The historical results here do not establish an edge for the live baseline.

[Live inputs](../../../reports/forward/sources.md) · [Tests](test_model.py) · [Contract matching](../feeds.py) · [Live results reader](../report.py)
