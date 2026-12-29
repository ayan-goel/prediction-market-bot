# Passive quotes in quiet books

The first screen used the hour beginning six hours before Premier League kickoff or 24 hours before college tipoff. The follow-up used four one-hour windows beginning 12, 6, 3 and 2 hours before tipoff in the **same college games**. This follow-up is exploratory and was added after seeing few qualifying quotes.

| Sample | Valid market windows | Slow windows | Modeled filled sides | Net |
| --- | ---: | ---: | ---: | ---: |
| [Premier League](../../reports/slow/quotes.csv) | 208 | 1 | 0 | $0 |
| [College](../../reports/slow/college.csv) | 88 | 63 | 0 | $0 |
| [College follow-up](../../reports/slow/extended.csv) | 458 | 35 | 4 | +$0.5152 |

Of 70 matches, 208 of 210 individual soccer outcomes had usable quotes. Among 226 college games with closing lines, 136 matched Kalshi tickers and 88 had usable early quotes. The follow-up’s 35 slow windows covered 30 games. Four trades cost $0.0148 in modeled fees. The two with valid five-minute marks moved an average of 1¢ against the maker. With 100 units ahead, only two trades qualify and the result drops to **−$0.0476**. This sample cannot establish profitability.

## Replay and live test

[Archive](archive.py) · [Replay](replay.py) · [Forward runner](paper.py) · [Summary](summary.py) · [Execution tests](test_replay.py) · [Live tests](test_paper.py)

Use one contract on each side, a spread of at least 2¢ and no more than ten prior-hour prints totaling 100 contracts. Use a minute close at most five minutes old. Exclude blocks, validate aggressor side and complements, and deduplicate trades. Ignore the first five seconds. Touches deplete the queue but cannot fill. A later trade strictly through the limit must cover the remaining queue and at least one additional unit. Hold any filled side to the verified cash payout. Historical queue sizes are unavailable. The ten-unit case is a sensitivity assumption.

Forward quotes use two real books 5–90 seconds apart. Require unchanged prices, use the larger displayed queue per side and cap spread at 15¢. No cancellation improves priority. The issued quotes expire after an hour. The next cycle retrieves public prints and markouts, then checks settlement. Reserve at most $50 across unresolved maker pairs, separately from taker studies. One virtual unit at each price does not prove a real order would fill or leave the tape unchanged. [Reward scenarios](../rewards) are never credited to cash.

Run from the repository root after collecting the [college sample](../college). Exchange API archiving can change the availability of these recent endpoints.

```bash
cd research
uv run --frozen python -m slow.archive ../captures/maker
uv run --frozen python -m slow.archive ../captures/ncaa ../captures/college/hoops.json
uv run --frozen python -m slow.archive ../captures/extended ../captures/college/hoops.json extended
uv run --frozen python -m slow.replay ../captures/maker ../reports/slow/quotes.csv
uv run --frozen python -m slow.replay ../captures/ncaa ../reports/slow/college.csv
uv run --frozen python -m slow.replay ../captures/extended ../reports/slow/extended.csv 12 6 3 2
```
