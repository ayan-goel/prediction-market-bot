# College basketball

**The closing line still wins.** The sample covers Division I games outside the ACC, Big East, Big Ten, Big 12 and SEC. Exclude either team’s membership in those conferences and require at least five earlier games. Prices from DraftKings are a public comparison, not a claim that the sportsbook is the sharpest available.

| Evaluation | Games | Basic model | Fitted model | Closing market |
| --- | ---: | ---: | ---: | ---: |
| First check, Dec 15–27, 2026 | 226 | .1897 | — | .1747 |
| Second model validation, Dec 15–23, 2025 | 189 | .1863 | .1851 | .1713 |
| Second model holdout, Jan 1–14, 2026 | 531 | .2054 | .2071 | .1987 |
| Final check, Jan 15–24, 2026 | 436 | — | .2008 | .1982 |

Brier scores measure mean squared probability error. Lower is better. The first check picked 160 winners against 167 for the closing favorite. Subsequent checks used earlier seasons that had not been evaluated during the first check. They are retrospective. All closing odds use both sides from the same pregame provider with the overround removed.

- [Basic model](hoops.py) adjusts capped scoring margins for opponent strength and home court. [Tests](test_hoops.py)
- [Ridge fit](fit.py) adds effective shooting, free throws per attempt, rebounds, rest and a change in the state of the game venue as a travel proxy. It trained on 1,209 games from 2024–25. [Weights](weights.json) · [Predictions](holdout.csv) · [Tests](test_fit.py)
- [Opening-price adjustment](adjust.py) used 362 other January 2025 games to select a weight between 0 and 25% for the fitted model. It chose zero. The opener alone scored .1993 versus .1982 at close on the final 436 games. ESPN BET supplied the earlier calibration lines and DraftKings the later lines. [Predictions](adjusted.csv)
- [Forward observations](watch.py) log model inputs, Kalshi depth, current sportsbook consensus and subsequent pregame line snapshots. A one-unit paper entry requires both the forecast and a consensus of at least three parent books to clear costs on the same side. [Availability](availability.py) matches full player names within the same team against prior minutes. It records a separate sensitivity estimate, capped at four probability points. This estimate never changes a prior forecast or initiates a trade. [Tests](test_watch.py) · [Availability tests](test_availability.py)

## Timing and data

[ESPN scoreboards](https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/scoreboard) and results are retrieved through [the archive script](season.py). Historical data can be revised. The model excludes the entire preceding calendar day, all same-day games and future results. Box scores and odds archives do not reliably establish when every field was first visible. Treat these as forecast comparisons only. No historical injury, starter or same-day line is backfilled.

The forward journal records local receipt times for the [Covers availability list](https://www.covers.com/sport/basketball/ncaab/injuries), ESPN projections and recent boxes, consensus odds and exchange quotes. Prior starters, minutes and play counts describe completed games. They do not confirm today’s starters. A source with no coverage is unknown. The history seed contains completed results through December 26, received before the first college decisions. Raw API replies stay local.

```bash
cd research
uv run --frozen python -m college.hoops ../captures/college
uv run --frozen python -m college.season ../captures/college
uv run --frozen python -m college.fit ../captures/college ../strategies/college
uv run --frozen python -m college.adjust ../captures/college ../strategies/college
```
