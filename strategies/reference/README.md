# Drift toward an outside price

[Distance calculation](drift.py) · [Tests](test_drift.py) · [Live comparison](../college/watch.py) · [Book pairing](../../engine/python/fair.py)

From six hours before kickoff to the last pregame minute, Kalshi’s distance to the normalized [Betfair Exchange closing odds](https://www.football-data.co.uk/mmz4281/2627/E0.csv) fell by 0.78¢ on average across [208 soccer contracts](../../reports/slow/quotes.csv). From 24 hours before tipoff, the distance to the DraftKings closing line fell by 1.18¢ across [88 college markets](../../reports/slow/college.csv).

These are hindsight comparisons. Closing odds were not available to trade at the earlier time. The smaller gaps do not imply a profit after spreads or fees. For a prospective comparison, the college journal records Action Network consensus only when at least three parent books match the same teams and start time. The quotes are public sportsbook estimates without a guarantee of sharpness. Missing consensus blocks the paper entry.
