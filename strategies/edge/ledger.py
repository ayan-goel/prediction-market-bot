"""Join chronological tests and predeclared confirmation slices without re-ranking."""

import argparse
from collections import defaultdict
from pathlib import Path
from edge.catalog import FIELDS, table, write, money, pct
from edge.rounds import sign_test


def cohort_p(rows, count):
    groups = defaultdict(float)
    for row in rows:
        # Assets in one 15-minute interval share market shocks. Never count each
        # coin as an independent trial, even when the outcomes happen to agree.
        pnl = row["pnl"]
        value = (
            -float(row["price"]) * float(row["qty"]) - float(row["fee"])
            if pnl in ("NA", None)
            else float(pnl)
        )
        groups[row["cluster"]] += value - 0.01 * float(row["qty"])
    return sign_test(list(groups.values()), count)


def merge_rows(original, confirmation, horizons, entries):
    names = {r["strategy"] for r in original}
    count = len(names) + len(horizons)
    merged = []

    def emit(row):
        merged.append(
            {
                k: row.get(k)
                for k in (
                    "strategy",
                    "kind",
                    "round",
                    "period",
                    *FIELDS,
                    "adjusted_p",
                    "verdict",
                )
            }
        )

    # Count all venue and asset subsets as additional hypotheses. Rescale even the
    # prior checks, so truncating the research process cannot lower the haircut.
    for r in [*original, *confirmation]:
        if r["strategy"] not in names:
            raise ValueError("unregistered strategy")
        p = r.get("adjusted_p")
        p = min(1.0, float(p) * count / len(names)) if p not in ("NA", None) else None
        emit(
            {
                "period": "prospective",
                "round": "forward",
                "verdict": "Separate confirmation, no reselection.",
                **r,
                "adjusted_p": p,
            }
        )
    for row in horizons:
        subset = [
            r
            for r in entries
            if r["venue"] == row["venue"]
            and r["strategy"] == row["strategy"]
            and (row["assets"] == "all" or r["symbol"] in ("BTC", "ETH"))
        ]
        name = "_".join(
            ["quarter", row["venue"].lower(), row["assets"].lower(), row["strategy"]]
        )
        emit(
            {
                **row,
                "strategy": name,
                "period": "prospective",
                "kind": "scheduled",
                "round": "forward",
                "adjusted_p": cohort_p(subset, count),
                "verdict": "Time-matched short contract test. At most twelve independent quarter hours.",
            }
        )
    if len(set((r["strategy"], r["period"]) for r in merged)) != len(merged):
        raise ValueError("repeated trial key")
    return merged


def add_pages(base, rows):
    heading = "## Prospective check"
    for r in rows:
        if r["period"] != "prospective" or r["kind"] == "scheduled":
            continue
        path = base / "ideas" / (r["strategy"] + ".md")
        original = path.read_text().split(heading, 1)[0].rstrip()
        n = int(r["trades"])
        closed = int(r["closed"])
        if n == 0:
            note = "No matched entry in the new recording."
        else:
            label = (
                "Conditional basket value"
                if r["kind"] == "conditional"
                else "Closed net"
            )
            hit = pct(float(r["hit"])) if closed else "unavailable"
            note = (
                f"{n:,} entries, {closed:,} closed or matched. {label} was {money(float(r['net']))} including fees on closed positions. Total fees across all orders were {money(float(r['fees']))}. "
                f"Hit rate was {hit}, drawdown {money(float(r['drawdown']))} and peak capital {money(float(r['peak']))}. "
                f"After charging outstanding principal and 1¢ extra per unit, the result was {money(float(r['stress']))}."
            )
        path.write_text(
            f"{original}\n\n{heading}\n\n{note}\n\n[Forward test](../forward.md) · [Combined ledger](../all-trials.tsv)\n"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("catalog", type=Path)
    base = parser.parse_args().catalog
    rows = merge_rows(
        *(
            table(base / file)
            for file in (
                "ledger.tsv",
                "confirmation.tsv",
                "quarter-hours.tsv",
                "quarter-entries.tsv",
            )
        )
    )
    write(base / "all-trials.tsv", rows)
    add_pages(base, rows)
    print(len(rows), "rows", len({r["strategy"] for r in rows}), "rules and slices")
