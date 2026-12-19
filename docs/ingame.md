# Exploratory in-game reference for December 18, 2026

The hypothesis is that a game winner market may adjust slowly to a score change. This reconstruction tests a deliberately simple score model against the recorded books. **The receipt times are assumed.** No contemporaneous sports feed was captured. Historical play corrections and delays longer than a minute could change the result. Keep this diagnostic separate from evidence of executable historical returns.

## Which inputs survived review

- **Archived ESPN win probability was excluded.** ESPN's [NBA summary](https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event=401910133) and [college summary](https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/summary?event=401920419) link probabilities to plays by ID. The corresponding [NBA](https://sports.core.api.espn.com/v2/sports/basketball/leagues/nba/events/401910133/competitions/401910133/probabilities?limit=600) and [college](https://sports.core.api.espn.com/v2/sports/basketball/leagues/mens-college-basketball/events/401920419/competitions/401920419/probabilities?limit=600) records have modification times hours after the plays. They cannot establish what value was visible a minute later. The [NHL endpoint](https://sports.core.api.espn.com/v2/sports/hockey/leagues/nhl/events/401891810/competitions/401891810/probabilities?limit=1) reported that probabilities were unsupported.
- **In-game sportsbook odds and a calibrated win predictor remain untested here.** Neither has a verified time-of-receipt history in these recordings. A future test needs live archived updates, including corrections and actual local receipt times.
- **Score and clock were retained for an exploratory test.** The [NBA](https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=20261218), [NHL](https://site.api.espn.com/apis/site/v2/sports/hockey/nhl/scoreboard?dates=20261218) and [men's college](https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/scoreboard?dates=20261218&groups=50&limit=500) scoreboards identify the competitions. Their summaries give individual scoring events, game clocks and UTC wall times. These public records can be revised too. The model never uses the December 18 final score, winner, postgame probability or future plays to infer an earlier state.

## Model and timing

Use the sample standard deviation of home minus away regulation points or goals in completed games scheduled December 10–16 Eastern, leaving a full day before this slate. Take the first four NBA quarters, three NHL periods or two college halves. This gives one fixed scale per league for both tapes.

| Source | Earlier games | Standard deviation | Train games | Train rows | Holdout games | Holdout rows |
|---|---:|---:|---:|---:|---:|---:|
| `ingame_nba` | 54 | 16.054 | 12 | 4,602 | 12 | 4,442 |
| `ingame_nhl` | 52 | 2.612 | 6 | 2,388 | 7 | 1,840 |
| `ingame_ncaab` | 288 | 20.710 | 25 | 15,375 | 17 | 4,577 |

For a home lead of `d`, fraction of regulation left `r` and league scale `s`, the home probability is `NormalCDF(d / (s * sqrt(r)))`. Use the complement for away. The model assumes equal strength, symmetric remaining scoring and variance proportional to time. It assigns a tie even odds. Team quality, home advantage, possession, power plays and discrete goals can all matter. A large deviation can reflect model error, especially in mismatched college games.

Read plays in feed order. Rebuild scores from scoring plays and require agreement with each play's running score. A scoring play without a wall time or an impossible clock stops the sequence. Skip observations whose wall times go backwards. Use the last accepted update at each timestamp. Basketball clocks count down and hockey clocks count up. Stop updates with three minutes or less left in regulation to cover the assumed one-minute delay plus two-minute validity. Overtime is excluded.

Use the [reference format](references.md) with one input, assumed receipt at play wall time plus 60 seconds and exclusive expiry 120 seconds later. Keep receipts from the first tape event to the nominal end rounded down to seconds, about 2:30–8:30 p.m. and 8:52–11:07 p.m. Eastern. Do not carry a quote across the recording gap. Games can span both periods, and multiple sides or venues for the same game are dependent.

## Matching and execution limits

Require December 18 Eastern, agreement of event ID, start time and ordered team IDs across scoreboard and summary, and exact manifest labels in the starting cohort. Only full-game winner markets qualify. Use the Kalshi ticker's team suffix and the named first Polymarket outcome stored by [universe.py](../research/universe.py). College aliases are specific to this slate. At neutral sites the listing order can differ, including [Florida Atlantic](https://external-api.kalshi.com/trade-api/v2/markets/KXNCAAMBGAME-26DEC18LCHIFAU-FAU) and [Davidson](https://external-api.kalshi.com/trade-api/v2/markets/KXNCAAMBGAME-26DEC18DAVDRKE-DAV). Postponements and voids may settle differently across venues.

The files contain 22,365 training observations on 129 IDs and 10,859 holdout observations on 77 IDs. They include matching references even when the market has expired. **Keep the replay's independent market expiry and liquidity checks.** Only 151 of 7,455 Polymarket training rows and none of 597 holdout rows precede their manifest expiry, before applying any extra buffer. These counts measure coverage only.

## Reproduce

Run from `research/` with the original manifests. Use a shared cache for both windows and new output filenames. Keep that cache for exact reproduction because ESPN may revise its records.

```bash
.venv/bin/python -m edge.ingame /path/to/pilot-day/markets.jsonl train.tsv --window train --cache espn-cache
.venv/bin/python -m edge.ingame /path/to/risk/night/markets.jsonl holdout.tsv --window holdout --cache espn-cache
.venv/bin/python -m pytest -q edge/test_ingame.py
```
