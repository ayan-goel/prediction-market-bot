# Contradictory prices

[Screen](sweep.py) · [Tests](test_sweep.py) · [Earlier depth replay](../../reports/strategy-sweep/baskets.md)

An exhaustive three-way soccer market pays $1 for all YES legs together or $2 for all NO legs, assuming normal binary settlement. For six temperature bins those totals are $1 and $5. Check both against the sum of executable-side prices plus taker fees. Require every leg to have a valid quote in the same exact minute.

No positive net gap appeared across 29 complete [soccer snapshots](../../reports/slow/quotes.csv) and six complete [weather snapshots](../../reports/weather/markets.tsv) under the current rounding convention. Even a positive candle comparison cannot verify simultaneous depth. The earlier event replay found just $0.20 of conditional value across eight disjoint opportunities after 250 ms. No new live basket runner is justified.
