"""Streaming readers and a daily research screen for the native paper engine."""

import argparse
import csv
import gzip
import json
import math
from collections import Counter
from pathlib import Path

HORIZONS = (1, 10, 60)


def events(root):
    """Yield receipt us, manifest index, kind, exchange us, and signed level pairs."""
    with gzip.open(root / "events.tsv.gz", "rt") as src:
        for line in src:
            t, index, kind, exchange, *levels = line.split()
            if kind == "E":
                if src.read(1):
                    raise ValueError("trailing data")
                return
            if len(levels) % 2 or kind not in ("S", "U", "D", "T", "G", "X", "Y", "N"):
                raise ValueError("bad event")
            pairs = list(zip(map(int, levels[::2]), map(int, levels[1::2])))
            yield int(t), int(index), kind, int(exchange), pairs
    raise ValueError("missing end record")


def table(path):
    with path.open() as src:
        for row in csv.DictReader(src, delimiter="\t"):
            yield {k: v if k == "id" else float(v) for k, v in row.items()}


def fills(root):
    with (root / "markets.jsonl").open() as src:
        ids = [json.loads(line)["id"] for line in src]
    for row in table(root / "fills.tsv"):
        yield dict(row, id=ids[int(row["index"])])


def metrics(row, source, seconds):
    prefix = f"{source}{seconds}_"
    count = row[prefix + "n"]
    # Preserve missing follow-up as missing. Zero would mask censoring at the end of a run.
    return tuple(
        100 * row[prefix + k] / count if count else None for k in ("move", "net")
    )


def evaluate(row):
    result = dict(
        id=row["id"],
        spread_c=row["spread"] * 100,
        depth=row["depth"],
        trades_h=3600 * row["trades"] / max(1, row["seconds"]),
        coverage=min(1.0, row["eligible"] * 10 / max(1, row["seconds"])),
        gaps=row["gaps"],
        observations=row["proxy60_n"],
        score=None,
    )
    for h in HORIZONS:
        result[f"move{h}_c"], result[f"net{h}_c"] = metrics(row, "proxy", h)
        result[f"paper_move{h}_c"], result[f"paper_net{h}_c"] = metrics(row, "fill", h)
    # Half-window coverage and 30 observations remove isolated spikes. Discount small samples
    # and queues large relative to flow. This is a screening heuristic, never expected profit.
    n = result["observations"]
    if (
        n >= 30
        and result["coverage"] >= 0.5
        and result["net10_c"] is not None
        and row["depth"] >= 5
        and row["spread"] > 0
    ):
        edge = min(result["net10_c"], result["net60_c"], result["spread_c"] / 2)
        flow = min(1.0, row["volume"] / row["depth"])
        weight = math.sqrt(math.log1p(result["trades_h"])) * flow * n / (n + 50)
        result["score"] = (
            edge * weight * result["coverage"] / math.sqrt(1 + row["gaps"])
        )
    return result


def totals(rows):
    summary = Counter()
    for r in rows:
        for key in (
            "books",
            "changes",
            "gaps",
            "trades",
            "volume",
            "quotes",
            "fills",
            "filled",
            "fees",
            "cash",
            "pnl",
        ):
            summary[key] += r[key]
        summary["markets"] += 1
        summary["observed"] += bool(r["books"])
        summary["quoted"] += bool(r["quotes"])
        summary["filled_markets"] += bool(r["fills"])
        summary["gross_position"] += abs(r["position"])
        summary["open_markets"] += abs(r["position"]) > 1e-8
        for h in HORIZONS:
            for metric in ("n", "move", "net"):
                name = f"fill{h}_{metric}"
                summary[name] += r[name]
    # Cash already includes paid fees. Adding signed movement to mark-to-market P&L would
    # count the same price move twice. Report the two diagnostics side by side instead.
    return dict(summary)


def write_rows(path, rows):
    if not rows:
        path.write_text("")
        return
    with path.open("w", newline="") as out:
        writer = csv.DictWriter(
            out, fieldnames=rows[0], delimiter="\t", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(
            {k: round(v, 8) if isinstance(v, float) else v for k, v in r.items()}
            for r in rows
        )


def charts(root, output, summary):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4), layout="constrained")
    health = list(table(root / "health.tsv"))
    left.step(
        [r["seconds"] / 3600 for r in health],
        [r["pnl"] for r in health],
        where="post",
        color="#166155",
        linewidth=1.4,
    )
    left.set(title="Paper equity after fees", xlabel="Hours since start", ylabel="USD")
    observed = [
        (h, *metrics(summary, "fill", h)) for h in HORIZONS if summary[f"fill{h}_n"]
    ]
    if observed:
        for offset, index, label, color in [
            (-0.19, 1, "Midpoint move", "#bd542d"),
            (0.19, 2, "Net markout", "#166155"),
        ]:
            right.bar(
                [i + offset for i in range(len(observed))],
                [v[index] for v in observed],
                0.36,
                label=label,
                color=color,
            )
        right.set_xticks(
            range(len(observed)),
            [f"{h}s\nn={int(summary[f'fill{h}_n'])}" for h, *_ in observed],
        )
        right.legend(frameon=False, loc="best")
    else:
        right.text(
            0.5, 0.5, "No eligible follow-up", ha="center", transform=right.transAxes
        )
        right.set_xticks([])
    right.set(title="Average move after a simulated fill", ylabel="Cents per contract")
    for axis in (left, right):
        axis.axhline(0, color="#5b6870", linewidth=0.7)
        axis.spines[["right", "top"]].set_visible(False)
        axis.grid(axis="y", alpha=0.15)
    fig.savefig(output / "paper.png", dpi=150)
    plt.close(fig)


def analyze(root, output):
    output.mkdir(exist_ok=True, parents=True)
    summary = totals(table(root / "stats.tsv"))
    venues = {
        v: totals(r for r in table(root / "stats.tsv") if r["id"].startswith(v))
        for v in "KP"
    }
    ranked, traded = [], []
    with (
        (root / "markets.jsonl").open() as manifest,
        (output / "scores.tsv").open("w") as scores,
    ):
        writer = None
        for row, line in zip(table(root / "stats.tsv"), manifest, strict=True):
            spec = json.loads(line)
            if spec["id"] != row["id"]:
                raise ValueError("manifest index mismatch")
            result = dict(
                evaluate(row),
                label=spec["label"],
                cohort="daily" if spec["main"] else "later",
            )
            if writer is None:
                writer = csv.DictWriter(
                    scores, fieldnames=result, delimiter="\t", lineterminator="\n"
                )
                writer.writeheader()
            writer.writerow(result)
            if spec["main"] and result["score"] is not None:
                ranked.append(result)
            if row["fills"]:
                traded.append(
                    dict(
                        result,
                        **{
                            k: row[k]
                            for k in (
                                "fills",
                                "filled",
                                "fees",
                                "position",
                                "cash",
                                "pnl",
                                "fill1_n",
                                "fill10_n",
                                "fill60_n",
                            )
                        },
                    )
                )
    ranked.sort(key=lambda r: (-r["score"], r["id"]))
    traded.sort(key=lambda r: -r["pnl"])
    write_rows(output / "candidates.tsv", ranked[:50])
    write_rows(output / "inventory.tsv", traded)
    summary.update(screened=len(ranked), positive=sum(r["score"] > 0 for r in ranked))
    data = dict(total=summary, venues=venues)
    (output / "summary.json").write_text(json.dumps(data, indent=2) + "\n")
    charts(root, output, summary)
    print(json.dumps(summary))
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("capture", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    analyze(args.capture, args.output)
