# External reference prices

The default paper strategy uses book imbalance. With `--references FILE`, it uses the latest available estimate for the exact market and keeps its existing inventory adjustment. Only markets with a current estimate can be selected. When the estimate expires, the strategy stops accepting fills on that market and withdraws its quotes.

## Collect alongside a session

Use a fixed daily manifest, then run this in a separate terminal. The collector needs no credentials. It creates a new file and appends observations as public data arrives.

```bash
uv run --project research --frozen research/references.py captures/day.jsonl captures/fair.tsv \
  --until "$(( $(date +%s) + 21600 ))"
```

For a new live paper session, start the recorder after the file exists.

```bash
build/record captures/day.jsonl captures/external 21600 --references captures/fair.tsv
```

The recorder checks for completed rows about every 15 seconds. The reference file is independent of the exchange tape. Keep both to reproduce the experiment. Replay can observe a new line slightly earlier than live polling did.

## Replay and measure

Use a completed capture and a reference file from the same time window. The optional subset step filters the December 18 study universe without modifying the original tape. Drop that step and use the original capture path to replay all markets.

```bash
uv run --project research --frozen research/subset.py captures/run captures/subset build/thin
build/simulate captures/subset captures/priced --references captures/fair.tsv
uv run --project research --frozen research/reversion.py captures/priced
```

`midpoints.tsv` samples the last known book before each UTC minute. `deviations.tsv` compares that midpoint with a reference on five-minute boundaries. The reference is fixed at the start, even if the forecast changes later. `reversion.tsv` groups the observations by venue and source.

A signal fires when the absolute gap is at least 2¢. At one and five minutes, a smaller absolute gap counts as reversion. Signed movement toward the initial estimate is positive. A move past the estimate can be positive but still leave a larger gap. Observations spanning a sequence gap or missing a valid endpoint are omitted from that horizon. The one-hour expiry buffer applies at each sampled endpoint. Rates count contract observations, so complementary sides and correlated strikes are not independent trials.

An improving midpoint does not guarantee a passive fill or cover the spread, fees or hedging costs. Read the simulated inventory and P&L separately. A forecast can be wrong even when the estimated gap is large.

## Source coverage

Sports use the Eastern calendar date at startup. Add `--days 3` to collect two more slates. The expanded collector covers NBA, NHL, college basketball and football, plus NFL spreads and totals. It skips NFL moneylines because a tie can push. All require exact matches at three independent books. The economic and weather mappings below were checked for December 18, 2026 and switch off for later dates. The generic price input works on any date.

- **NBA and NHL.** The [Action Network scoreboard](https://www.actionnetwork.com/odds) supplies pregame American odds. For each paired market, divide each implied probability by the sum of both. Combine at least three distinct parent books by median. Match team, Eastern game date, full game and exact half-point line. Drop alternate and live lines. A Kalshi suffix of 4 means a team must win by 4 or more, matching a sportsbook line of −3.5. Polymarket matching checks the named outcome. Different postponement and void rules remain a risk.
- **Fed.** Use the [New York Fed effective rate](https://markets.newyorkfed.org/api/rates/unsecured/effr/last/5.json) and February 2027 [Fed funds futures](https://finance.yahoo.com/quote/ZQG27.CBT/). The February average follows the January meeting. Under a hold or 25 bp hike assumption, divide the expected rate change by 0.25 percentage points. Reject results outside the binary model.
- **WTI.** The Kalshi December 21 settlement contract specifies February 2027 [crude futures](https://finance.yahoo.com/quote/CLG27.NYM/). Estimate threshold probabilities from a one-session lognormal model using the standard deviation of completed daily log returns in the past month.
- **Treasury yield.** Use [December 10-year yield futures](https://finance.yahoo.com/quote/10YZ26.CBT/) as a proxy for the December 22 Pyth observation. Assume two sessions with an 8 bp daily standard deviation. The benchmark and dates differ. This is a sensitivity check.
- **CPI.** No matching free December CPI futures quote was verified. [Bloomberg reported the launch delay](https://news.bloomberglaw.com/securities-law/kalshi-delays-cpi-futures-launch-as-it-seeks-more-institutions). The separate [Cleveland Fed nowcast](https://www.clevelandfed.org/indicators-and-data/inflation-nowcasting) uses an assumed normal forecast error of 0.15 percentage points. Apply the release’s one-decimal rounding before comparing the monthly increase with the strike.
- **Weather.** Take the maximum of all 24 local [NWS hourly forecasts](https://api.weather.gov/gridpoints/OKX/34,45/forecast/hourly) for Central Park on December 19. Assume a normal 3°F error and round to whole degrees for the Kalshi New York City high bins. The grid forecast can differ from the station observation.

These are model estimates. A futures price alone does not identify a distribution. Yahoo Finance quotes can be delayed. Reject quotes more than one hour old, check market data every five minutes and expire estimates within seven minutes or at game start. CPI and weather refresh every 30 minutes and expire after 40 minutes. The forecast error assumptions have not been calibrated on held-out data.

## Add a source

Emit one tab-separated row per estimate with no header. Columns are receipt time in UTC microseconds, exclusive expiry in UTC microseconds, exact manifest ID, outcome probability from 0 to 1, source name without spaces and count of independent inputs. Append in strictly increasing receipt order per market. Choose one source per ID or combine upstream. The recorder ignores a partial final line. The C++ `PriceSource` callback also accepts a custom provider for an ID and receipt time.

Verify dates, contract months and resolution rules before adding a new slate to [the collector](../research/references.py). Expired mappings must not roll into another contract automatically.

## Compare against the same opportunities

Run a second simulation with the identical tape, latency, fee schedules and reference file. This control still requires a fresh reference to quote but uses the book microprice for valuation. It separates the effect of changing the fair value from the effect of narrowing coverage. The two strategies can accumulate different inventory or hit risk limits at different times.

```bash
build/simulate captures/subset captures/control --control captures/fair.tsv
```
