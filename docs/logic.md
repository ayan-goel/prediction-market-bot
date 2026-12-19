# Within-venue price bounds

Run from `research/` with the project's Python. The two positional arguments are a frozen market manifest and the destination file.

```bash
.venv/bin/python -m edge.logic markets.jsonl logic.tsv --cache rules.json.gz
.venv/bin/python -m pytest -q test_logic.py
```

Without a cache the mapper makes public GET requests. A new cache stores contract terms, token identities and event identifiers. Reuse it for the same manifest. Supply a fresh path for a new universe. A missing candidate rule fails the run. The scanner reads the six fields in `logic.tsv`. The adjacent `logic.tsv.json` lists all ten variants even when a manifest lacks an eligible basket.

Only unique initial instruments with a known taker rate and positive expiry enter the map. The cutoff is the earliest frozen expiry in each basket. The mapper never reads the tape, current prices or results. Gamma's default listing can omit closed contracts, so the lookup also requests missing slugs from the closed list and then directly. Public terms checked after collection may differ from their original wording. Retain the rule snapshot to reproduce a run.

## Hypotheses and exclusions

| Definition | Rule check | Excluded cases |
|---|---|---|
| Adjacent score totals and spreads | Match public event and rule text after replacing only the threshold. Require a half-point line and keep team, period and side fixed. Check Gamma's first token against the recorded label. | No pairing opposing favorites, mixing regular and precise series, whole-point pushes or using a different early resolution rule. |
| Adjacent player thresholds | Check the Kalshi player identifier, statistic series, game and public count in the rule. | No protected variants or comparisons across players. Inactivity can trigger a discretionary settlement. |
| Adjacent price thresholds | Check Kalshi's strict or inclusive strike against the stated index, crypto or CPI cut. Match Polymarket daily above contracts by event, title price and Binance candle rule. | No intraday touches, calendar spreads or different observation times. |
| Two-way game sides | Require both team codes to reconstruct the dated Kalshi matchup and identical game terms. NFL ties pay 50¢ each. | Never treat two soccer winners as exhaustive. Polymarket's ordinary paired winner tokens share one instrument and belong in the separate crossed-book check. |
| Three-way soccer | Require two teams and the regulation draw. For Polymarket, require the draw to win and both teams to lose under the common no-result fallback. | Only the EPL, La Liga, Serie A and Bundesliga templates are enabled. Missing draws and unfamiliar fallback clauses fail. |
| Daily highs and lows | Check both tails and each interior interval for exact adjacency at one station on one date. Kalshi uses whole degrees Fahrenheit or tenths Celsius in the matched rules. Polymarket must explicitly round to whole degrees, with identical descriptions and event IDs. | No mixed stations, partial ladders or missing tails. Hong Kong's decimal observations cannot prove coverage from integer Polymarket titles. |

For each adjacent pair buy YES at the lower strike and NO at the higher. Under a common settlement the payout is at least $1, including when both legs win. The reverse pair can pay zero. For a complete partition with one winner, buying all YES pays $1 and buying all NO pays $1 for every losing outcome. These test below-par asks and above-par bids. The map includes one basket per direction and no arbitrary subsets or nonadjacent pairs.

These are **conditional payout floors**. Independent fair-price rulings, cancellations, abandoned games, corrections, stale terms or incomplete fills can break the bound. Related lines for one fixture share a cluster within each venue. Kalshi weather is grouped conservatively by day and Polymarket weather by city and day. Separate venue IDs can still refer to the same real event. Cluster counts alone cannot establish independence.

## Public rule examples

- Kalshi [game sides](https://external-api.kalshi.com/trade-api/v2/events/KXNFLGAME-26DEC19CHIBUF), [totals](https://external-api.kalshi.com/trade-api/v2/events/KXNBATOTALPRECISE-26DEC18CHISAS), [player points](https://external-api.kalshi.com/trade-api/v2/events/KXNBAPTS-26DEC18CHISAS), [weather](https://external-api.kalshi.com/trade-api/v2/events/KXHIGHNY-26DEC18) and [index strikes](https://external-api.kalshi.com/trade-api/v2/events/KXINXU-26DEC18H1600)
- Polymarket [spread](https://gamma-api.polymarket.com/markets/slug/cbb-flatl-loych-2026-12-18-spread-away-11pt5), [draw](https://gamma-api.polymarket.com/markets/slug/epl-mac-hul-2026-12-19-draw), [temperature rounding](https://gamma-api.polymarket.com/markets/slug/lowest-temperature-in-nyc-on-december-19-2026-38f-39f) and [daily threshold](https://gamma-api.polymarket.com/markets/slug/bitcoin-above-46k-on-december-19-2026)
