# Strategy directory

The [engine](../engine) supplies capture and replay. This directory contains the hypotheses, their tests and results. All reported dollars are hypothetical. No strategy has established a reliable after-fee profit.

| Strategy | Status on December 28, 2026 | Evidence |
| --- | --- | --- |
| [Gas, TSA and movie scores](partial) | Stopped after holdout | Daily gas lost $0.67 on 18 signals with trade evidence. The other series lacked enough qualifying observations. |
| [NBA player thresholds](points) | Stopped after holdout | No observed offer cleared the 3¢ net hurdle in 2,385 confirmed triggers. |
| [Thin books](slow) | Forward paper test | Four modeled fills in a follow-up replay. A larger queue or canceling both sides on price changes reverses the sign. |
| [Short longshots](longshots) | Passive test only | No through-price fill in eight slow-market opportunities. Earlier aggressive entries lost money. |
| [Liquidity rewards](rewards) | Monitoring only | No projected payout at ten units per side across 46 two-sided books. |
| [College basketball](college) | Forward comparison | The fitted probabilities lagged the close on 531 games. New forecasts require sportsbook agreement to enter. |
| [Reference prices](reference) | Collecting contemporaneous lines | Closing-line convergence alone is not an executable signal. |
| [Brackets and related prices](brackets) | Historical screen | No net-positive basket across 35 complete same-minute observations. |
| [Portfolio market maker](market_making) | Baseline available for replay | Selective policy lost $5.39 on the independent recording. |
| [MLB winners](baseball) | Research retained | −$20.74 on 217 paper entries after fees. |
| [Weather](weather) | New entries paused | Historical and short forward samples both trailed the market. |
| [Public forecast models](forward) | Mixed | NBA, releases, politics, headlines, charts and earthquakes remain under observation. New crypto entries paused. |
| [Historical strategy sweep](edge) | Archive | [125 individual rule folders](edge/rules) include period results, code references and tests. |

## Running the research

Use the repository root for the following commands. Start only one writer per journal. A fresh run needs a network connection and an initial download of public college scoreboards. To examine a running journal, use a snapshot between cycles.

```bash
uv sync --project research --frozen
(cd research && uv run --frozen python -m forward.live ../captures/forward/forecasts.jsonl --all-feeds --pause-weak --studies --loop)
```

```bash
(cd research && uv run --frozen python -m forward.report ../captures/forward/forecasts.jsonl)
(cd research && uv run --frozen python -m slow.summary ../captures/forward/forecasts.jsonl)
```

The forecast report lists settled cash and probability errors per category. The passive report counts quoted pairs, filled sides, marks and settlement cash separately. Do not pool the two experiments. New simulations stop at **January 24, 2027, 11:59 p.m. Eastern**. The [project deadline](forward/stop_epoch.txt) has no runtime bypass.
