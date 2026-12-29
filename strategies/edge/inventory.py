"""Materialize one browsable folder per rule from the shared evaluation ledger."""

from collections import defaultdict
import csv
from pathlib import Path


def module(name, kind):
    if kind=="history":
        return "calibration"
    if name.startswith("cross_"):
        return "cross"
    if name.startswith("logic_"):
        return "logic"
    if name.startswith(("gap_", "lead_")):
        return "lead"
    if "ingame" in name:
        return "ingame"
    if name.startswith(("take_", "make_", "favorite", "extreme_", "short_", "fade_favorite",
                        "poly_favorite", "kalshi_favorite", "lottery", "last_hour", "earlier")):
        return "runner"
    return "micro"


def publish():
    root = Path(__file__).resolve().parent
    base = root.parents[1]/"reports"/"strategy-sweep"
    records = defaultdict(list)
    with (base/"all-trials.tsv").open() as stream:
        for r in csv.DictReader(stream,delimiter="\t"):
            records[r["strategy"]].append(r)
    index = ["# Historical strategies", "", "One folder per tested rule. Each contains its results and links to the shared implementation, tests and data notes.", "",
             "| Rule | Evidence | Holdout verdict |","| --- | --- | --- |"]
    for path in sorted((base/"ideas").glob("*.md")):
        key = path.stem
        rows = records[key]
        target = root/"rules"/key
        target.mkdir(parents=True, exist_ok=True)
        with (target/"results.tsv").open("w") as f:
            writer = csv.DictWriter(f,fieldnames=list(rows[0]),delimiter="\t",lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        kind = rows[0]["kind"]
        src = module(key,kind)
        test = "../../../../engine/python/test_logic.py" if src=="logic" else f"../../test_{src}.py"
        lines = path.read_text().splitlines()
        title = lines[0].removeprefix("# ")
        verdict = lines[2].strip("*")
        index.append(f"| [{title}]({key}) | {kind} | {verdict} |")
        archive = "../../../../reports/strategy-sweep"
        (target/"README.md").write_text(f"""# {title}

**{verdict}**

[Rule and historical evaluation]({archive}/ideas/{key}.md) · [Results](results.tsv) · [Data and assumptions]({archive}/reproduce.md)

[Implementation](../../{src}.py) · [Tests]({test}) · [Shared execution model](../../execution.py)

The results file contains the {len(rows)} recorded rows for `{key}`. Compare periods separately. Variants can use the same positions.
""")
    (root/"rules"/"README.md").write_text("\n".join(index)+"\n")


if __name__ == "__main__":
    publish()
