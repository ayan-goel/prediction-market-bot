# Strategy sweep

[Browse all 125 rule folders](rules) · [Holdout rankings](../../reports/strategy-sweep/ranked.md) · [Data and reproduction](../../reports/strategy-sweep/reproduce.md)

The [runner](runner.py) and [execution model](execution.py) share tape parsing, latency and accounting across rules. Their [tests](test_runner.py) and [fill tests](test_execution.py) cover the common path. Each individual folder links its implementation and tests and includes its own results from the [combined ledger](../../reports/strategy-sweep/all-trials.tsv). Rebuild those views with `python3 strategies/edge/inventory.py`.

No strategy in the original sweep passed the full economic and statistical checks on fresh data.
