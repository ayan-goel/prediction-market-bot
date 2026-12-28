"""Publish comparable paper results without pooling price-only or payoff-bound tests."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from edge.execution import Trade, stats
from edge.runner import SPECS
from edge.lead import META as LEAD
from edge.rounds import sign_test


def table(path):
    with path.open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write(path, rows):
    with path.open("w") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], delimiter="\t", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow(
                {
                    k: (
                        "NA"
                        if v is None or v == ""
                        else round(v, 8)
                        if isinstance(v, float)
                        else v
                    )
                    for k, v in r.items()
                }
            )


def basket_result(rows):
    filled = []
    for r in rows:
        # A basket is one decision. Charge stress on every leg, reserve complete capital
        # and use the conditional payout floor. Ignore any upside from double winners.
        qty = float(r["units"]) * len(r["legs"].split(","))
        fee = float(r["fees"])
        price = (float(r["capital"]) - fee) / qty
        filled.append(
            Trade(
                r["strategy"],
                r["cluster"],
                r["id"],
                1,
                qty,
                price,
                fee,
                int(r["entry_us"]),
                int(r["exit_us"]),
                float(r["pnl"]),
                0,
            )
        )
    return stats(filled, max((v.end for v in filled), default=0))


def corrected(row, n):
    return sign_test(list(row["by_event"].values()), n)


def screen(train, test, n):
    return all(
        r["closed"] >= 30
        and r["clusters"] >= 10
        and r["net"] > 0
        and r["stress"] > 0
        and r["leave_one_out"] > 0
        and corrected(r, n) < 0.05
        for r in (train, test)
    )


def verdict(a, b, n):
    if not b["trades"]:
        return "No qualifying holdout fill."
    if not b["closed"]:
        return "No closed holdout trade. All filled exposure remains open."
    if b["net"] <= 0:
        return "Closed trades did not cover costs on holdout."
    if b["floor"] <= 0:
        return "Open exposure could erase the closed profit."
    if b["stress"] <= 0:
        return "One extra cent per contract erases the holdout profit."
    if b["closed"] < 30 or b["clusters"] < 10:
        return "Too few holdout trades or event groups to rely on."
    if b["leave_one_out"] <= 0:
        return "Removing the best event group erases the stressed gain."
    if a["net"] <= 0 or a["stress"] <= 0:
        return "The earlier period failed the profit or cost test."
    if not screen(a, b, n):
        return "Fails the two-window sample or multiple-testing screen."
    return "Passes the initial screen. Independent prospective replication required."


def money(v):
    return "—" if v is None else ("−" if v < -0.000001 else "") + f"${abs(v):,.2f}"


def pct(v):
    return "—" if v is None else f"{100 * v:,.1f}%"


def metrics(a, b):
    def number(x):
        return f"{x:,.0f}"

    parts = ["| Metric | Development | Holdout |", "|---|---:|---:|"]
    for label, key, fmt in [
        ("Attempts", "attempts", number),
        ("Filled entries", "trades", number),
        ("Closed or matched", "closed", number),
        ("Still open", "unresolved", number),
        ("Event groups", "clusters", number),
        ("Profitable fraction", "hit", pct),
        ("Fees", "fees", money),
        ("Net on closed or matched positions", "net", money),
        ("After outstanding principal at risk", "floor", money),
        ("After another 1¢ per contract", "stress", money),
        ("Realized drawdown", "drawdown", money),
        ("Peak committed", "peak", money),
        ("Dollar-hours", "dollar_days", lambda v: f"{24 * v:,.2f}"),
        ("Return on peak capital", "roc", pct),
        ("Annualized on deployed dollar-time", "annual", pct),
    ]:
        parts.append(f"| {label} | {fmt(a[key])} | {fmt(b[key])} |")
    return "\n".join(parts)


def basket_detail(a, b):
    def section(r):
        n = int(r.get("gross_episodes", 0))
        after = int(r.get("net5_episodes", 0))
        duration = (float(r.get("gross_us", 0)) / n / 1000) if n else None
        return [
            r.get("tested", 0),
            r.get("observed", 0),
            n,
            r.get("net_episodes", 0),
            after,
            r.get("survive250", 0),
            r.get("survive1s", 0),
            r.get("partial250", 0),
            r.get("conflicts", 0),
            f"{duration:.2f}" if duration is not None else "—",
            f"{float(r.get('gross_max_us', 0)) / 1000:,.2f}",
            f"{100 * float(r.get('gross_max_margin', 0)):.3f}",
            f"{100 * float(r.get('net5_max_margin', 0)):.3f}",
            f"{float(r.get('net5_max_depth', 0)):,.2f}",
        ]

    labels = [
        "Pairs or baskets mapped",
        "Simultaneously quoted",
        "Gross episodes",
        "Positive after fees",
        "Also five units deep",
        "Survived 250 ms",
        "Survived 1 s",
        "Partial matches at 250 ms",
        "Shared-leg conflicts",
        "Mean gross duration, ms",
        "Longest gross duration, ms",
        "Maximum gross gap, ¢",
        "Maximum net gap at size, ¢",
        "Maximum bottleneck depth at net gap",
    ]
    parts = ["| Opportunity | Development | Holdout |", "|---|---:|---:|"]
    for label, x, y in zip(labels, section(a), section(b), strict=True):
        parts.append(f"| {label} | {x} | {y} |")
    return "\n".join(parts)


def read_round(base):
    descriptions = {**SPECS, **LEAD}
    rounds = {k: 1 for k in descriptions}
    values = {}
    bounds = {}
    for split in ("train", "holdout"):
        values[split] = json.loads((base / f"{split}-trials/results.json").read_text())
        values[split].update(json.loads((base / f"{split}-lead.json").read_text()))
        for rnd in (2, 3):
            out = base / f"{split}-r{rnd}"
            if not out.is_dir():
                continue
            meta = json.loads((out / "specs.json").read_text())
            descriptions.update(meta)
            rounds.update(dict.fromkeys(meta, rnd))
            values[split].update(json.loads((out / "results.json").read_text()))
        for family in ("cross", "logic"):
            descriptions.update(
                json.loads((base / family / (split + ".tsv.json")).read_text())
            )
        descriptions["crossed_book"] = (
            "A reported same-book cross may indicate inconsistent state.",
            "Check positive bid minus ask. Both outcomes use the same instrument.",
            "The opposite side is derived by complement, so this is a data diagnostic only.",
            "Record independently actionable instruments before interpreting any apparent cross.",
        )
        source = base / f"baskets-{split}"
        bounds[split] = {r["strategy"]: r for r in table(source / "summary.tsv")}
        trades = defaultdict(list)
        for r in table(source / "trades.tsv"):
            trades[r["strategy"]].append(r)
        for key in descriptions.keys() - rounds.keys():
            values[split][key] = dict(
                attempts=int(bounds[split].get(key, {}).get("net5_episodes", 0)),
                **basket_result(trades[key]),
            )
    if set(values["train"]) != set(values["holdout"]) or set(values["train"]) != set(
        descriptions
    ):
        raise ValueError("inconsistent hypothesis sets across splits")
    return descriptions, rounds, values, bounds


def classification(key):
    if key == "crossed_book":
        return "diagnostic"
    if key.startswith(("cross_", "logic_")):
        return "conditional"
    if "ingame" in key:
        return "reconstructed"
    return "paper"


def page(root, key, desc, group, a, b, n, bounds):
    hypothesis, method, limit, change = desc
    decision = verdict(a, b, n)
    if group == "conditional":
        decision = "Conditional on all legs filling and common settlement. " + decision
    if group == "reconstructed":
        decision = "Diagnostic with assumed timestamps. " + decision
    if group == "diagnostic":
        decision = "Same-book crosses cannot count as independent trades."
    data = "Earlier six-hour and later 135-minute order book recordings on December 18, Eastern time."
    if group in ("conditional", "diagnostic"):
        data += " Entries are tested on every relevant change, with a 250 ms delay. Basket results assume the stated payoff floor. Full and partial episodes are counted separately."
    else:
        data += " A minute grid uses fresh, two-sided books. Order size is five and arrival takes 250 ms. A partial execution counts once per order."
    if group == "reconstructed":
        data += (
            " The [score model](../../../docs/ingame.md) uses reconstructed play times."
        )
    text = f"""# {key.replace("_", " ").title()}

**{decision}**

## Hypothesis and test

{hypothesis} {method}

{data} {limit}

{metrics(a, b)}

The holdout cluster sign check after correction for {n} variants is {corrected(b, n):.4g}. A value of 1 also covers no evidence. Annualization is mechanical and ignores idle cash.
"""
    if group in ("conditional", "diagnostic"):
        text += (
            "\n"
            + basket_detail(
                bounds["train"].get(key, {}), bounds["holdout"].get(key, {})
            )
            + "\n"
        )
    text += f"""
## What would change the verdict

{change}

[Catalog](../README.md) · [Execution and testing rules](../protocol.md)
"""
    (root / "ideas" / (key + ".md")).write_text(text)
    return decision


FIELDS = [
    "attempts",
    "trades",
    "closed",
    "unresolved",
    "units",
    "fees",
    "net",
    "floor",
    "hit",
    "drawdown",
    "peak",
    "dollar_days",
    "roc",
    "annual",
    "clusters",
    "stress",
    "leave_one_out",
]


def index(root, records):
    holdout = [r for r in records if r["period"] == "holdout"]
    lines = [
        "# Strategy index",
        "",
        "Each link opens a rule, both periods, costs, risk and a verdict. Rankings use closed net dollars within each evidence type. The strategies overlap and cannot be added together. Blank returns mean no measurable trade.",
        "",
        "[Overview](README.md) · [Trial ledger](ledger.tsv) · [Protocol](protocol.md)",
    ]
    for group, label in [
        ("paper", "Depth-tested paper trades"),
        ("conditional", "Conditional basket floors"),
        ("reconstructed", "Reconstructed inputs"),
        ("history", "Indicative candle scenarios"),
        ("diagnostic", "Book diagnostics"),
    ]:
        group_rows = [r for r in holdout if r["kind"] == group]
        if not group_rows:
            continue
        active = [r for r in group_rows if int(r["closed"] or 0)]
        active.sort(key=lambda r: (-float(r["net"]), r["strategy"]))
        lines += ["", f"## {label}", ""]
        if active:
            lines += [
                "| Holdout rule | Closed | Open | Net | Fees | Hit | Drawdown | Peak tied |",
                "|---|---:|---:|---:|---:|---:|---:|---:|",
            ]
            for r in active:
                key = r["strategy"]
                name = key.replace("__", " · ").replace("_", " ")
                lines.append(
                    f"| [{name}](ideas/{key}.md) | {int(r['closed']):,} | {int(r['trades']) - int(r['closed']):,} | {money(float(r['net']))} | {money(float(r['fees']))} | {pct(float(r['hit']))} | {money(float(r['drawdown']))} | {money(float(r['peak']))} |"
                )
        missing = [r for r in group_rows if not int(r["closed"] or 0)]
        if missing:
            lines += ["", "### No closed result", ""]
            for r in missing:
                key = r["strategy"]
                lines.append(
                    f"- [{key.replace('_', ' ')}](ideas/{key}.md) · {r['verdict']}"
                )
    (root / "ranked.md").write_text("\n".join(lines) + "\n")


def publish(base, root):
    descriptions, rounds, v, bounds = read_round(base)
    folder = root / "ideas"
    folder.mkdir(exist_ok=True)
    history = table(root / "calibration/ledger.tsv")
    family_size = len(descriptions) + len({(r["venue"], r["variant"]) for r in history})
    records = []
    for key, desc in sorted(descriptions.items()):
        group = classification(key)
        a, b = v["train"][key], v["holdout"][key]
        decision = page(root, key, desc, group, a, b, family_size, bounds)
        for split, row in (("train", a), ("holdout", b)):
            item = {k: row[k] for k in FIELDS}
            records.append(
                dict(
                    strategy=key,
                    kind=group,
                    round=rounds.get(key, 1),
                    period=split,
                    **item,
                    adjusted_p=corrected(row, family_size),
                    verdict=decision,
                )
            )
    for r in history:
        key = r["venue"].lower() + "_" + r["variant"]
        values = dict.fromkeys(FIELDS)
        if r["n"]:
            values.update(
                trades=r["n"],
                closed=r["n"],
                unresolved=0,
                units=int(r["n"]) * 5,
                fees=r["fees"],
                net=r["net"],
                floor=r["net"],
                hit=r["hit"],
                drawdown=r["realized_drawdown"],
                peak=r["peak"],
                dollar_days=float(r["dollar_hours"]) / 24,
                roc=float(r["net"]) / float(r["peak"]) if float(r["peak"]) else None,
                annual=float(r["annualized_pct"]) / 100
                if r["annualized_pct"]
                else None,
                clusters=r["events"],
                stress=r["net_plus_cent_cost"],
            )
        decision = (
            "No historical paired quotes available."
            if not r["n"]
            else "Indicative prices only. No depth evidence."
        )
        records.append(
            dict(
                strategy=key,
                kind="history",
                round=1,
                period=r["split"],
                **values,
                adjusted_p=None,
                verdict=decision,
            )
        )
        if r["split"] == "holdout":
            train = next(
                t
                for t in history
                if t["split"] == "train"
                and t["variant"] == r["variant"]
                and t["venue"] == r["venue"]
            )
            stats_lines = "No executable bid/ask observations were available."
            if r["n"]:
                stats_lines = "| Period | Scenarios | Net | Hit rate | Fees | Drawdown | Peak tied | Annualized |\n|---|---:|---:|---:|---:|---:|---:|---:|\n"
                for t in (train, r):
                    if t["n"]:
                        stats_lines += f"| {t['split']} | {t['n']} | {money(float(t['net']))} | {pct(float(t['hit']))} | {money(float(t['fees']))} | {money(float(t['realized_drawdown']))} | {money(float(t['peak']))} | {float(t['annualized_pct']):,.1f}% |\n"
            (folder / (key + ".md")).write_text(f"""# {key.replace("_", " ").title()}

**{decision}**

Extreme prices may misstate outcome frequency. Test {r["side"].replace("_", " ")} at the {r["threshold_pct"]}% YES threshold in the {r["window"].replace("_", " ")} sample. Use the first qualifying observation per contract, five contracts held to settlement, and taker fees when quotes exist. The [historical study](../calibration/README.md) covers December 1–12 for development and December 13–17 for holdout.

{stats_lines}

A new depth-checked replay with the same horizons and timestamps could change this verdict. Annualization ignores idle time.

[Catalog](../README.md) · [Historical ledger](../calibration/ledger.tsv)
""")
    index(root, records)
    write(root / "ledger.tsv", records)
    for split in ("train", "holdout"):
        write(root / (split + "-episodes.tsv"), list(bounds[split].values()))
        trades = table(base / f"baskets-{split}/trades.tsv")
        if trades:
            write(root / (split + "-baskets.tsv"), trades)
    print(f"{len(records)} evaluations across {family_size} variants")
    if len(records) != 2 * family_size:
        raise ValueError("incomplete trial ledger")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("base", type=Path)
    parser.add_argument("root", type=Path)
    publish(**vars(parser.parse_args()))
