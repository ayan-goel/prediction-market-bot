# Live sources and forecast rules

These are prospective, uncalibrated baselines. The test records the first eligible forecast for each Kalshi event and never replaces it with a later prediction. This avoids counting the same unsettled question as a new observation every half-hour. It also means later injury updates, headlines and revisions do not change an existing forecast.

## Markets

| Category | Kalshi series | Public input and prediction |
| --- | --- | --- |
| Sports | KXNBAGAME | [ESPN](https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard) pregame win projection, current team depth charts and matchup injury lists. |
| News | KXNYTHEAD | Overlap between the [New York Times homepage](https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml) and [politics](https://rss.nytimes.com/services/xml/rss/nyt/Politics.xml) RSS feeds as a proxy for political prominence on the front page. |
| Politics | KXTRUMPADMINLEAVE | Recent mentions of an official by full name and departure language in the same feeds, applied to the time remaining before an annual deadline. |
| Economics | KXCPI and KXPAYROLLS | Bureau of Labor Statistics releases for [seasonally adjusted CPI](https://api.bls.gov/publicAPI/v2/timeseries/data/CUSR0000SA0) and [nonfarm employment](https://api.bls.gov/publicAPI/v2/timeseries/data/CES0000000001). |
| Entertainment | KXTOPSONG | [US iTunes song rankings](https://itunes.apple.com/us/rss/topsongs/limit=100/json) as a proxy for the next Billboard Hot 100 winners. Only chart metadata is used. |
| Crypto | KXBTCD and KXETHD | [Coinbase Exchange](https://api.exchange.coinbase.com/products/BTC-USD/ticker) spot and recent hourly closes for BTC and ETH thresholds. |
| Earthquakes | KXBIGGESTQUAKEMONTH | The [USGS catalog](https://earthquake.usgs.gov/fdsnws/event/1/) supplies both a historical rate and evidence that a threshold has already been reached. |
| Weather | Seven daily maximum series | The original [weather protocol](README.md) remains unchanged. |

## Assumptions worth testing

**Basketball.** Match date and both teams and require a scheduled start 30 minutes to 48 hours away. Select one side per game. The first player at each position on ESPN’s depth chart is a projected first unit. It is not a confirmed starting lineup. Missing or ambiguous positions exclude the game. Each player listed out contributes 1 to the team’s injury burden, doubtful 0.8, questionable 0.5 and day-to-day 0.35. Reserves receive 15% of this weight. Adjust the home win projection by 1.5 percentage points per unit of excess opposing burden, capped at four points either way. The ESPN projection might already reflect player availability.

**Headlines and politics.** Count only RSS items published in the last week. For banner headline markets, shift midpoint log odds by 0.6 times the difference between the observed share of homepage items also in the politics feed and 20%. Online coverage is a weak proxy for print layout. For departures, start at a 0.20 annual hazard and multiply by the exponential of 0.12 per named item plus 0.6 per named item with an exit term, capping the exponent at 1.5. Without a match, the forecast uses the base hazard alone. Keyword counts can confuse speculation with fact. The collector stores aggregate features and source timestamps, without the article text. No language model is called.

**Releases.** Use only the next calendar month after the latest published observation. Combine the last three monthly changes and up to twelve changes with equal weight on the two means. The normal forecast uses sample standard deviation with floors of 0.12 percentage points and 75,000 jobs. Account for publication rounding before comparing with a strict strike. Only the live release vintage is used. BLS checks are spaced at least six hours apart per series.

**Entertainment.** Match unique normalized song titles. A ranked entry gets weight equal to its rank raised to −1.2. Normalize across the returned chart plus one unit of weight for songs outside it. Sales rankings omit streaming and airplay. Different artists can record the same title.

**Crypto.** Require 6 hours to 8 days until close. Use spot less than two minutes old and the last 167 returns between consecutive completed hourly candles within 14 days. Never bridge a gap. Scale volatility by the square root of remaining hours and assume zero expected simple return under a lognormal model. Kalshi uses a one-minute CF Benchmarks average, so basis risk remains.

**Earthquakes.** Estimate a constant rate for each magnitude from USGS events since January 2017 up to the earlier of month start and observation time. Apply a Poisson probability to the remaining interval. Skip any threshold already reached during the target month. Revisions and aftershock clustering can invalidate the estimate.

## How to compare categories

The [collector](../../research/forward/feeds.py) requires an open binary contract with no result, at least an hour to close, a two-sided price and at most 1,000 contracts of trailing 24-hour volume. Up to twelve narrow-spread strikes per event are retained. Ties favor central prices. Each quote uses a fresh, individually timestamped book. The one-unit paper decision follows the original 3¢ after-fee hurdle and repeated depth check. The collector verifies standard quadratic taker terms and allows at most one paper position per event. It checks for finalized binary payouts after scheduled close. An event remains pending until all selected outcomes can be verified.

Run the following between collection cycles or on a copy of the journal.

```bash
python3 research/forward/report.py captures/forward/forecasts.jsonl
```

Compare model and midpoint Brier scores on the same resolved contracts. Lower is better. Net dollars include fees on settled paper fills. A null result means there is no settled sample yet. Market counts can overstate the independent evidence because many strikes share one event. Look for improvement across many distinct events before treating a category as promising.
