"""Read the forecast journal without fetching any new observations."""

import argparse
import json
from pathlib import Path
from statistics import mean

if __package__:
    from .live import Journal
else:
    from live import Journal


def summary(rows):
    forecasts = {}
    fills = {}
    scores = {}
    for row in rows:
        d = row["data"]
        target = {"forecast": forecasts, "execution": fills, "score": scores}.get(row["kind"])
        if target is None:
            continue
        if d["event"] in target:
            raise ValueError("duplicate observation")
        target[d["event"]] = d
    categories = {}
    for key, d in forecasts.items():
        # Original v1 weather records predate category labels and stay byte-identical.
        categories.setdefault(d.get("category", "weather"), []).append(key)
    result = {}
    for category, keys in sorted(categories.items()):
        final = [scores[k] for k in keys if k in scores]
        paired = [r for event in final for r in event["scores"]]
        # Score all matched forecasts, even passes. Cash changes only on
        # settled fills. Null distinguishes pending results from realized zero.
        result[category] = dict(
            events=len(keys), markets=sum(len(forecasts[k]["quotes"]) for k in keys),
            selected=sum(bool(forecasts[k]["order"]) for k in keys),
            filled=sum(fills[k]["filled"] for k in keys if k in fills),
            settled_events=len(final), scored=len(paired),
            model_brier=mean(q["model_brier"] for q in paired) if paired else None,
            market_brier=mean(q["market_brier"] for q in paired) if paired else None,
            settled_fills=sum(d["filled"] for d in final),
            net=round(sum(d["net"] for d in final), 4) if final else None,
        )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("journal", type=Path)
    args = parser.parse_args()
    if not args.journal.is_file():
        parser.error("journal does not exist")
    with Journal(args.journal) as tape:
        print(json.dumps(summary(tape.rows), indent=2, allow_nan=False))
