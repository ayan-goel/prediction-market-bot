"""Publish the predeclared prospective window separately from selection results."""

from collections import defaultdict
import argparse
import json
from pathlib import Path
from edge.catalog import basket_result, classification, corrected, table, write, FIELDS
from edge.confirmation import cohort, FIRST
from edge.runner import markets


def validate(base, root):
    out = base / "forward"
    frozen = table(root / "ledger.tsv")
    kinds = {r["strategy"]: r["kind"] for r in frozen if r["period"] == "holdout"}
    results = json.loads((out / "trials/results.json").read_text())
    results.update(json.loads((out / "lead.json").read_text()))
    bounds = {r["strategy"]: r for r in table(out / "baskets/summary.tsv")}
    trades = defaultdict(list)
    for r in table(out / "baskets/trades.tsv"):
        trades[r["strategy"]].append(r)
    summary = []
    for name, kind in sorted(kinds.items()):
        if kind == "history" or kind == "reconstructed":
            continue
        if kind in ("conditional", "diagnostic"):
            r = dict(
                basket_result(trades[name]),
                attempts=int(bounds.get(name, {}).get("net5_episodes", 0)),
            )
        else:
            r = results[name]
        summary.append(
            dict(
                strategy=name,
                kind=classification(name),
                **{k: r[k] for k in FIELDS},
                adjusted_p=corrected(r, len(kinds)),
            )
        )
    write(root / "confirmation.tsv", summary)
    write(root / "confirmation-episodes.tsv", list(bounds.values()))
    matched = table(out / "baskets/trades.tsv")
    if matched:
        write(root / "confirmation-baskets.tsv", matched)
    horizon_rows = table(out / "horizons.tsv")
    write(root / "quarter-hours.tsv", horizon_rows)
    if (out / "entries.tsv").exists():
        write(root / "quarter-entries.tsv", table(out / "entries.tsv"))
    manifest = base / "live/markets.jsonl"
    raw = [json.loads(line) for line in manifest.read_text().splitlines()]
    results = {}
    for venue in ["K", "P"]:
        for line in (out / f"{venue}.tsv").read_text().splitlines():
            key, at, value, event = line.split("\t")
            results[key] = (at, value)
    contracts = []
    for spec, m in zip(markets(manifest), raw, strict=True):
        info = cohort(spec, m["label"])
        if not info or not FIRST <= info[1] < FIRST + 12 * 900:
            continue
        at, payout = results.get(spec.key, (None, None))
        contracts.append(
            dict(
                id=spec.key,
                symbol=info[0],
                start=info[1],
                expiry=spec.expiry,
                resolved_us=at,
                payout=payout,
            )
        )
    if contracts:
        write(root / "quarter-contracts.tsv", contracts)
    print(
        len(summary),
        "frozen rules,",
        len(contracts),
        "short contracts,",
        sum(r["payout"] is not None for r in contracts),
        "resolved",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("base", type=Path)
    p.add_argument("root", type=Path)
    validate(**vars(p.parse_args()))
