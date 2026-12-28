"""Compare nonoverlapping five-minute signals with a fixed, contemporaneous reference."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

from analysis import write_rows

MINUTE = 60000000


def samples(path):
    with path.open() as src:
        for row in csv.DictReader(src, delimiter="\t"):
            yield dict(
                us=int(row["us"]),
                id=row["id"],
                generation=int(row["generation"]),
                source=row["source"],
                mid=float(row["mid"]),
                fair=float(row["fair"]) if row["fair"] else None,
            )


def compare(values):
    lookup = {(r["id"], r["us"]): r for r in values}
    output = []
    for (key, t), r in lookup.items():
        if t % (5 * MINUTE) or r["fair"] is None:
            continue
        gap = r["fair"] - r["mid"]
        # Two cents exceeds a standard one-cent tick. Keep small observations in the
        # denominator so the trigger rate does not condition on later price changes.
        out = dict(r, gap_c=gap * 100, large=abs(gap) >= 0.02 - 1e-10)
        for seconds in (60, 300):
            follow = lookup.get((key, t + seconds * 1000000))
            valid = follow and follow["generation"] == r["generation"]
            out[f"toward_{seconds}"] = None
            out[f"reduced_{seconds}"] = None
            if valid and out["large"]:
                # A changed forecast must never count as the exchange moving. Even a
                # move in the right direction can overshoot the fixed starting level.
                diff = follow["mid"] - r["mid"]
                out[f"toward_{seconds}"] = (1 if gap > 0 else -1) * diff * 100
                out[f"reduced_{seconds}"] = int(abs(gap - diff) < abs(gap) - 1e-10)
        output.append(out)
    return output


def group_stats(signals):
    groups = defaultdict(list)
    for row in signals:
        groups[(row["source"], row["id"][0])].append(row)
    summary = []
    for (source, venue), rows in sorted(groups.items()):
        n = len(rows)
        large = sum(r["large"] for r in rows)
        result = dict(
            source=source,
            venue=venue,
            contracts=len({r["id"] for r in rows}),
            n=n,
            large=large,
            deviation_rate=large / n,
            median_abs_c=median(abs(r["gap_c"]) for r in rows),
        )
        for seconds in (60, 300):
            completed = [r for r in rows if r[f"reduced_{seconds}"] is not None]
            result[f"valid_{seconds}"] = len(completed)
            result[f"reverted_{seconds}"] = sum(
                r[f"reduced_{seconds}"] for r in completed
            )
            result[f"rate_{seconds}"] = (
                result[f"reverted_{seconds}"] / len(completed) if completed else None
            )
            result[f"mean_toward_c_{seconds}"] = (
                mean(r[f"toward_{seconds}"] for r in completed) if completed else None
            )
        summary.append(result)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("simulation", type=Path)
    root = parser.parse_args().simulation
    observations = compare(samples(root / "midpoints.tsv"))
    write_rows(root / "deviations.tsv", observations)
    write_rows(root / "reversion.tsv", group_stats(observations))
    print(len(observations), "priced observations")
