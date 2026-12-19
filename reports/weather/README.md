# Can free weather forecasts beat Kalshi?

**No demonstrated edge.** On the July 2026 holdout, the equal-weight forecast earned just $0.10 before fees on 148 hypothetical orders. Taker fees cost $9.47, leaving **−$9.37**. Kalshi’s own midpoint predicted the outcome more accurately than any of the seven alternatives on its matched sample.

No rule qualified for a multi-day live paper test. The archive did not establish resting order size, and none of the price or trade-print scenarios passed the date-level significance requirement after correcting for multiple tests. All amounts below are hypothetical.

![July forecast errors and indicative returns](holdout.png)

## What was tested

We verified 3,864 contracts in 644 daily-high markets across seven cities. May and June were development. July’s 217 city-days were scored with calibration parameters frozen before July began. The decision time was 9 a.m. local civil time. Each model could choose one five-contract YES or NO purchase per city-day.

The model estimated the probability that the reported high would land in each temperature range. It used each station's historical forecast errors to correct the mean and estimate uncertainty. A 5¢ or 10¢ threshold required that much expected advantage **after** paying the bid-ask spread and taker fee. We rejected a trade if the next minute's quote was missing, crossed, one-sided or worse. An improved price got no extra credit.

**Settlement matters.** All sampled contracts explicitly cite the NWS daily climate report. The [December New York contract](https://external-api.kalshi.com/trade-api/v2/markets/KXHIGHNY-26DEC19-B44.5) names The Weather Company. These results do not establish how the strategy would perform under the later rules.

## July results

| Forecast | 5¢ orders | 5¢ net | 10¢ orders | 10¢ net | Model Brier | Market Brier |
|---|---:|---:|---:|---:|---:|---:|
| Equal-weight forecasts | 148 | −$9.37 | 111 | −$16.46 | .1535 | .1338 |
| GFS grid | 168 | −$10.63 | 154 | −$19.26 | .1864 | .1338 |
| GFS station guidance | 156 | −$12.47 | 143 | −$14.12 | .1589 | .1338 |
| HRRR grid | 161 | −$16.88 | 156 | −$14.09 | .1772 | .1338 |
| NWS point forecast | 99 | −$32.45 | 89 | −$26.34 | .1718 | .1350 |
| NOAA National Blend | 164 | −$47.96 | 143 | −$41.39 | .1651 | .1338 |
| Half forecast, half market | 5 | −$7.29 | 2 | +$0.03 | .0904 | .0869 |

Thirteen of fourteen quote scenarios lost money. The only positive row earned **$0.0255 on two orders**. The half-market blend needed all six bins quoted and had only six usable July dates and no eligible development orders. The no-trade benchmark earned zero with no capital at risk.

The equal-weight 5¢ rule selected 193 orders. Of the 148 still available by price one minute later, 50 won. Its mean quoted spread was 1.64¢, maximum realized drawdown was $36.89, and peak committed capital was $13.55. Another 1¢ of cost per contract would bring net P&L to −$16.77.

Brier scores are squared probability errors, lower being better. Each model is compared to the same ticker midpoints on the same dates. Across 785 eligible July quotes, the equal-weight model's error exceeded the market's by .0197. The 95% date-resampled interval was +.0076 to +.0323. This comparison weights each date equally and keeps cities and strikes from the same day together. It is descriptive, not a test of tradability.

## Why the apparent winner fails

The best print-conditioned result was **+$11.38** for GFS. It came from 18 scenarios across 17 days. The 5¢ and 10¢ thresholds selected the same 18 scenarios. The broader 5¢ quote test lost $10.63. Restricting to subsequent trades changes which outcomes enter the sample, and a print does not show that our order could have filled.

We checked 5,148 public trades across the 644 city-days. The stricter proxy required five units traded on the same side at our exact limit after the decision, as well as the next-minute quote check. No proxy reached the minimum of 30 July orders. No accessible free archive verified five units resting after latency. Missing depth is recorded as unavailable, never as a zero-dollar return.

The [frozen protocol](protocol.md) counted seven model choices, two entry thresholds and three evidence types. All 42 hypotheses remain in the [trial ledger](trials.tsv) for both periods. The date-level sign test uses daily P&L after an extra 1¢ per contract. Every measurable July test had a Bonferroni-adjusted probability of 1. A sign test does not measure expected dollars. The economic and data-quality checks apply separately.

## Data and reproducibility

- [Forecast timing and locations](forecasts.md) · [NBM release verification](blend.md) · [NWS settlement checks](markets.md) · [Depth and print evidence](liquidity.md)
- [Calibration parameters](fits.tsv) · [Paired probability scores](paired.tsv) · [Reliability bins](calibration.tsv) · [Order decisions](decisions.tsv)
- [All quoted prices and payouts](markets.tsv) · [Post-decision trades](liquidity.tsv) · [Coverage](liquidity_coverage.tsv)

The [order file](decisions.tsv) includes each model's best proposal before threshold and liquidity checks. Its P&L column is the counterfactual result if filled. Do not sum those rows. The ledger applies all filters and treats overlapping variants independently. It reports drawdown, hit rate, cash tied up, dollar-hours and simple annualized return on deployed dollar-time. Annualizing these short, hypothetical exposures does not forecast a yearly return.

Run the following from the repository root after installing [the research environment](../../docs/setup.md). The commands use the committed files offline.

```bash
export PYTHONPATH=research
research/.venv/bin/python -m weather.evaluate reports/weather
research/.venv/bin/python -m weather.validate reports/weather
research/.venv/bin/python -m weather.chart reports/weather
```

The independent audit rechecks the 2,773 proposals against published payouts and recalculates cash costs using decimal arithmetic. It also compares 624 distinct city-days with separately parsed full-day NWS text bulletins. All matched. Earlier observations enter fitting only after settlement, with a minimum of 20 per station and model.
