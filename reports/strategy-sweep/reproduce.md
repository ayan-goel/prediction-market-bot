# Audit and reproduction

The [ledger](ledger.tsv) includes all strategies, even those with no priced trades. Match each development row to its holdout row by strategy name. The [index](ranked.md) links to the method, result, limitation and next test for each one. Different hypotheses may use the same trade. Never sum them into one account.

## Data

- Public historical markets cover December 1–17, 2026. [The calibration archive](calibration/README.md) includes every forecast and indicative entry. The historical price-only exercises use a different holdout and cannot validate depth.
- The [development recording](../2026-12-18) covers about 2:30–8:30 p.m. Eastern on December 18. It has 905,244,760 events. The [holdout](../replication) ran from 8:52–11:07 p.m. Eastern and contains 132,531,215 events. The minute grids retained 11,550,985 and 667,255 book rows respectively. Only original cohort instruments qualify. Some games and instruments appear in both windows.
- Terminal checks used public Kalshi market results matching the final binary payout. Polymarket required a resolved status or automatic resolution, closed state, binary outcome prices and exact first-token ID. Polymarket settlement checks were limited to a scheduled-end window around the sessions (Unix seconds 1797520000–1797730000). One 50-token Gamma request failed after retries. Missing outcomes remain unpriced. The strategy clocks use only payouts known by the end of the corresponding recording.
- The [external inputs](../../docs/references.md) were sampled separately. Late futures data was frequently too old. NBA and NHL in the first session were joined by college basketball and football and selected NFL lines in the second. [Reconstructed in-game scores](../../docs/ingame.md) are exploratory. Final quotes are never used as historical odds.
- The minute engine checks the most recent complete two-sided book. A price-protected taker can receive an improvement at 250 ms but cannot cross a worse quote. Entry fees use the rule in the manifest. A passive order must survive the delay at its initial touch and clear the displayed queue against opposing prints. It can receive a partial execution. The exit uses a marketable five-unit-or-smaller order after its own delay, provided the entire size is available. The venue minimum applies. Unfilled releases retry at the next four minute boundaries. Unresolved units do not generate realized gains or losses.
- The [basket scanner](baskets.md) checks event time continuously, including size changes, invalidations and a one-second delay test. Unlike the directional portfolios its results are conditional payout floors. The original tapes and transient execution files are large local research inputs. The repository contains the aggregate results, basket details and historical observations, not the full raw books.

## Reading the numbers

Dollar figures use five-unit clips and no leverage. There is no portfolio-wide stop in this hypothesis screen. Each rule can allocate across all qualifying markets. The simulation does not consume historical book liquidity for another strategy. Very large losses can reflect millions of repetitions. Compare hit rates, cash tied and risk rather than net dollars alone.

`net` sums realized after-fee results or conditional matched floors. `floor` also deducts every unresolved entry outlay. `stress` deducts a further cent per traded unit, separately on each basket leg. `fees` includes fees paid on outstanding positions. `drawdown` is the largest peak-to-trough decline in cumulative closed results, grouping simultaneous releases. It misses interim inventory risk. `peak` counts simultaneous fully collateralized positions including opening fees, without netting. It excludes unfilled quotes. On partially filled maker orders, lockup covers only the filled quantity from arrival. `roc` is closed net divided by peak capital. `annual` mechanically scales the return on deployed dollar-days. A minute-scale turnover rate can become absurd when multiplied by a year. No annual return is forecast.

Event groups use the dated matchup or event portion of the ticker or slug when available. Some related contracts still have different keys and unrelated ones sometimes share a key. The [multiple-testing screen](protocol.md) is a conservative rejection rule with imperfect groups, not a confidence guarantee. A high hit rate does not imply positive expected dollars.

## Regenerating the sweep

Build the project using [setup](../../docs/setup.md). From `research/`, set `B` to an empty work directory and `TRAIN` and `HOLDOUT` to the original capture folders. Reference inputs must be from the original observation windows. A later fetch cannot reconstruct their receipt times. The following commands assume the original capture clocks.

```bash
mkdir -p "$B"/{logic,cross,sports}
.venv/bin/python -m edge.results "$B" 1797653580000000 "$TRAIN/markets.jsonl" "$HOLDOUT/markets.jsonl"
for part in train holdout; do
  data=$TRAIN
  cutoff=1797643849719213
  if [ "$part" = holdout ]; then data=$HOLDOUT; cutoff=1797653219511823; fi
  ../build/grid "$data" "$B/$part.gz"
  .venv/bin/python -m edge.logic "$data/markets.jsonl" "$B/logic/$part.tsv"
  .venv/bin/python -m edge.cross "$data/markets.jsonl" "$B/cross/$part.tsv"
  .venv/bin/python -m edge.mapfile "$data/markets.jsonl" "$B/$part.map" "$B/logic/$part.tsv" "$B/cross/$part.tsv"
  ../build/combos "$data" "$B/$part.map" "$B/baskets-$part"
  .venv/bin/python -m edge.lead "$data" "$B/$part.gz" "$B/cross/$part.tsv" "$B/$part-lead.json" "$cutoff"
  .venv/bin/python -m edge.runner "$data" "$B/$part.gz" "$B/$part-trials" "$cutoff" \
    --references "$B/$part-references.tsv" "$B/sports/$part.tsv" --outcomes "$B/K.tsv" "$B/P.tsv"
  for round in 2 3; do
    .venv/bin/python -m edge.rounds "$B" "$data" "$part" "$cutoff" "$round" "$B/$part-references.tsv" "$B/sports/$part.tsv"
  done
done
.venv/bin/python -m edge.catalog "$B" ../reports/strategy-sweep
```

The official series, mapping and resolution endpoints may change or archive records. The [mapping checks](../../docs/cross.md) are specific to these dates. Do not apply this sample's dates, category labels or closing assumptions to future sessions without verifying them.

## Limits on interpretation

- Of the original active IDs, public lookups verified 9,126 Kalshi and 13,646 Polymarket binary results by the last query cutoff. Each earlier window still ignores later outcomes. A position without a price at exit can be much larger than the realized gain. The lower bound intentionally treats committed principal on unresolved positions as lost. The closed-only number intentionally does not.
- The 15-minute candle experiment is short on recorded overlap. The second book census excluded contracts with an estimated expiry inside an hour of launch. A separate forward window is needed for short-lived assets. Matched sports mappings are reused only for unchanged manifest indices.
- There was no timestamped historical in-play sportsbook consensus. [This reconstruction](../../docs/ingame.md) is not a substitute for proof of availability. The tape has no contemporaneous payrolls consensus, scheduled inflation release, trading holiday, or complete overnight period. The Friday flow calendar subsets have no weekend holdout. Precipitation could not be matched to a verified contract-specific forecast and resolution interval. No paid substitutes were used.
- Related dates are not always nested. Calendar spreads, bespoke combinations and synthetic replicas were excluded without verified payoff identities, compatible settlement exceptions and every required leg. The public archive did not provide synchronized historical depth for basket trades. The two recordings do.
- The lead/lag rules require matching time and price history on both sides. They trade one unhedged leg. They do not share the payout assumptions of the multi-leg monitor. They omit settlement credits on a failed exit and therefore retain that exposure in the downside bound.
- The two secondary filters were selected using development results only. None qualified for the final venue split. Applying further conditions after reading the holdout would turn it into a training set. The search therefore stopped at the prespecified filters. Model selection is not a substitute for a new recording.

## Prospective audit

Use the capture's archived manifest order and original clock. The [prospective collector](../../research/edge/prospective.py) appended short contracts to the second manifest. For this specific window, the first interval started at Unix second 1797655500. The final outcome cutoff was 1797667200. Keep the frozen results and original ID order under `$B`. Set `$B/live` to the prospective capture and `$B/late-ref.tsv` to its timestamped references. Do not reuse a mapping if the manifest prefix has changed.

```bash
mkdir "$B/forward"
.venv/bin/python -m edge.results "$B/forward" 1797667200000000 "$B/live/markets.jsonl"
../build/grid "$B/live" "$B/forward/minute.gz"
../build/combos "$B/live" "$B/holdout.map" "$B/forward/baskets"
.venv/bin/python -m edge.lead "$B/live" "$B/forward/minute.gz" "$B/cross/holdout.tsv" "$B/forward/lead.json" 1797667200000000
.venv/bin/python -m edge.confirmation "$B"
.venv/bin/python -m edge.validation "$B" ../reports/strategy-sweep
.venv/bin/python -m edge.ledger ../reports/strategy-sweep
```

The market-specific payout file records resolution timestamps. The clock-matched entry ledger records the order arrival time, signed side, count, entry fee and realized outcome. A contract can trigger several hypotheses. Never pool those entries into one portfolio.
