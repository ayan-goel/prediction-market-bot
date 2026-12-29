# Do prices lag partial public readings?

**Stop this experiment.** The daily gas strategy lost money before fees in the holdout. Weekly gas and movie quotes rarely supported a trade. TSA did not produce a testable entry. No rule qualified for a forward run. The existing paper service is unchanged.

## December 1–28 holdout

Each candidate buys one contract. A retained quote means the same or a better buying price was visible at the exact next minute. The stronger screen also requires a real, non-block trade for at least one unit on the same taker side, at or better than the limit, in the next five minutes.

| Series | Events | Input available | Selected | Retained | Net at retained prices | With trade evidence | Net with trade evidence |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Daily AAA gas | 28 | 28 | 27 | 23 | −$0.6752 | 18 | −$0.6691 |
| Weekly AAA gas | 4 | 4 | 3 | 2 | −$0.1804 | 1 | −$0.1590 |
| TSA weekly | 4 | 1 | 0 | 0 | — | 0 | — |
| Rotten Tomatoes | 8 | 6 | 3 | 3 | −$0.2022 | 2 | −$0.1595 |

These are hypothetical results at original limits after taker fees. Never sum the columns or the overlapping daily and weekly samples. The two movie observations occurred on one date. Dashes mean no measurable position.

### What failed

- **Daily gas.** The November 24–30 setup sample earned $1.2185 on six trade-supported signals. Only one of 18 won in December. The holdout lost $0.58 before fees, plus $0.0891 in fees. Another cent per entry takes it to −$0.8491. The 95% interval from 10,000 resamples of the 18 trade-supported dates was −$2.49 to +$1.83. Forecast error across 59 quoted strikes was .3226 versus .0756 for the market midpoint (Brier score, lower is better). A simple extrapolation of the previous three changes was a poor guide to the next reading.
- **Weekly gas.** [AAA contract terms](https://assets.kalshi.com/contract_terms/AAAGAS.pdf) specify one date’s national average. The weekly ticker is not an average of seven daily prices. On the three dates when both series had usable books, no combination of buying YES on the lower threshold and NO on the higher one cleared the 3¢ buffer after both fees.
- **TSA.** On three Sundays, only four daily readings could be verified by the decision time. Friday and Saturday settlements came on Monday. For December 27, six readings summed to 15,079,807. The estimate was 2,513,143 per day versus a [weekly settlement](https://assets.kalshi.com/contract_terms/TSAW.pdf) of 2,565,608. No strike had a usable two-sided quote at the checkpoint. This is insufficient evidence about profitability. Daily releases can be revised and the weekly rule permits fewer than seven days.
- **Movies.** Five of six usable prior scores matched settlement exactly. The sixth was off by one. Yet only three strikes had two-sided prices. The two trade-supported selections required the score to **rise** above the quoted percentage. [Avengers](https://en.wikipedia.org/w/index.php?oldid=1392677816) stayed at 40 and [Dune](https://en.wikipedia.org/w/index.php?oldid=1392682785) stayed at 77. Those cheap YES offers were consistent with the [strictly above rule](https://assets.kalshi.com/contract_terms/RT.pdf). The model assigned too much probability to a late change. The two excluded films had fewer than 30 reviews.

## Timing and liquidity limits

The [protocol](protocol.md) was committed before collecting prices. The exercise is retrospective. Settlement examples and the schedule were inspected first. Daily inputs use the latest settlement timestamp across the daily contracts as a conservative public-by time. This can miss earlier source updates. The movie inputs use only literal percentages and review counts in historical Wikipedia revisions available by 8:45 a.m. Eastern. Numeric arguments embedded in a revision are usable, but dynamically rendered scores are not. These are dated citations, not guaranteed real-time Rotten Tomatoes readings.

Kalshi’s public minute candles provide prices without displayed size. I could not verify historical depth at these exact decisions. The [PMXT archive](https://archive.pmxt.dev/) did not respond, and the [Kalshi Eye sample](https://huggingface.co/datasets/KalshiEye/kalshi-order-book-sample) covers other series and dates. The [largest eligible trade per check](prints.csv) reached ten units on 16 of 23 retained daily gas signals. The only supported weekly signal had 3.29 units. Later volume cannot establish that one unit was available when the order would have arrived. Missing or one-sided books were excluded. No paper fill is claimed.

## Reproduce

[Source logic](sources.py) · [Selection and fees](replay.py) · [Market join](study.py) · [Independent cash check](audit.py) · [Summary](summary.json)

| Period | Information available | Quotes and outcomes | Decisions |
| --- | --- | --- | --- |
| Setup | [Sources](setup-sources.csv) | [Markets](setup-quotes.csv) | [Selections](setup-decisions.csv) |
| Holdout | [Sources](holdout-sources.csv) | [Markets](holdout-quotes.csv) | [Selections](holdout-decisions.csv) |

Use [daily readings](readings.csv) for the as-of reconstruction. The decisions file records hypothetical net cash at each initial limit, including any rejected later. Only sum rows passing the relevant filter. The offline tests rebuild the forecasts, selections and fees from the published extracts.

```bash
uv run --project research --frozen pytest -q research/partial
```

To repeat the public downloads during the same exchange retention window, use a fresh local cache. The recent-market API rolls forward and old data may move to historical endpoints.

```bash
cd research
out=../strategies/partial
raw=../captures/public
uv run --frozen python -m partial.study "$raw" setup "$out"
uv run --frozen python -m partial.study "$raw" holdout "$out"
uv run --frozen python -m partial.audit "$raw" "$out"
```
