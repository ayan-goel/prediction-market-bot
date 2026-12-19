# Matching Kalshi and Polymarket sports contracts

Run from `research/` with a frozen manifest in tape index order.

```bash
.venv/bin/python -m edge.cross /path/to/markets.jsonl pairs.tsv
.venv/bin/python -m pytest -q edge/test_cross.py
```

The command writes basket definitions and a strategy catalog in `pairs.tsv.json`. It reads no quotes or results. The catalog includes both directions even when the manifest has no matches. Only initial listings with known taker coefficients qualify. Keep the original tape indices when filtering.

## What the pairs mean

A `_k` basket buys the named proposition on Kalshi and the opposite on Polymarket. A `_p` basket reverses the legs. One contract on each side pays **$1 in total if both venues grade consistently**. This is a conditional comparison before fees, slippage and funding costs. A missed second fill leaves an outright position.

The matcher covers NBA, NFL, NHL, college football and men's college basketball. It uses a league-specific team list and an exact date. Kalshi uses Eastern dates. NFL evening slugs can use the following UTC date, as in [Chicago at Buffalo](https://gamma-api.polymarket.com/events/slug/nfl-chi-buf-2026-12-20) on December 19 Eastern. Both listing orders are checked for neutral courts. Ambiguous joins and team code splits are excluded.

- For winners use only the first listed Polymarket team and its own Kalshi YES. Omit the other team's mirror contract and full-game half-point spreads to avoid duplicating winner exposure.
- For spreads require the exact first outcome for the team giving points. The integer suffix on Kalshi is the first winning margin. For example, [San Antonio by over 6.5 at halftime](https://external-api.kalshi.com/trade-api/v2/markets/KXNBA1HSPREAD-26DEC18CHISAS-SAS7) matches [San Antonio ahead by at least seven](https://gamma-api.polymarket.com/markets/slug/nba-chi-sas-2026-12-18-1h-spread-home-6pt5).
- For totals require Over as the first outcome and the same half-point conversion. Full-game team totals and first-half spreads and totals are separate NBA and NFL tests. First-half markets use the halftime score only.
- Missing teams, whole-number lines, player props, quarters, other leagues and non-sports contracts fall outside the verified mapping. Each game shares one cluster across lines and directions. Repeated games across tapes remain dependent.

## Time and verification

For these markets the frozen Polymarket end date approximates scheduled start. Use the earliest eligible time across lines of a fixture. First-half entries end there. Full-game entries also include the first 60 minutes after that time to allow early play while avoiding typical final whistles. Kalshi's frozen expected expiration generally lies three or six hours after start. Reject gaps outside zero exclusive to six hours inclusive. For gaps shorter than three hours, stop at the earlier of the fixture start and Kalshi expiration minus three hours. The cutoff uses no final scores or realized finish times. It cannot detect every delay, early clinch of a total or abandonment.

For the December 18 tapes I checked 1,975 distinct instrument pairs against public [Kalshi markets](https://external-api.kalshi.com/trade-api/v2/markets) by ticker and [Gamma markets](https://gamma-api.polymarket.com/markets) by slug, including closed listings. The audit checked Polymarket's first token ID and outcome, the date in both descriptions, the scoring period and the line against Kalshi's strike and the integer in the Polymarket rules. Some public game times differed from frozen end dates. The offline generator retains the frozen inputs. For new tapes, recheck team aliases and contract terms before attributing any value to the comparisons.

## Settlement differences

Kalshi's [basketball](https://assets.kalshi.com/contract_terms/BASKETBALLSPREADS.pdf) and [football](https://assets.kalshi.com/contract_terms/FOOTBALLTOTALS.pdf) rules include overtime for full games. Some Polymarket descriptions say only “in this game” and we assume the official final score including overtime. [NHL spreads](https://assets.kalshi.com/contract_terms/NHLSPREADS.pdf) include overtime and shootouts. [Polymarket hockey](https://gamma-api.polymarket.com/events/slug/nhl-car-col-2026-12-18) adds one goal for the shootout winner. Both [Kalshi](https://external-api.kalshi.com/trade-api/v2/markets/KXNFLGAME-26DEC20INDTEN-IND) and [Polymarket](https://gamma-api.polymarket.com/events/slug/nfl-ind-ten-2026-12-20) specify half value for an NFL tie.

Kalshi can use a fair price if a game does not start within 48 hours. Polymarket can use 50–50 at a specified calendar deadline or retain an already determined result. Abandonments, incomplete halves, official corrections, source differences and disputes can break parity. Confirm both settlements before counting realized profit.
