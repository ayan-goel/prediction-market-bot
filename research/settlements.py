"""Reconcile paper inventory against verified market payouts at a fixed cutoff."""

import argparse
import csv
from decimal import Decimal
from datetime import datetime
from pathlib import Path


def reconcile(rows, outcomes, cutoff):
    result = []
    for row in rows:
        key = row["id"]
        position = Decimal(row["position"])
        raw = Decimal(row["pnl"])
        cash = Decimal(row["cash"])
        adjusted = raw
        status = "marked" if position else "flat"
        if position and key in outcomes:
            at, payout = outcomes[key]
            if payout not in (0, 1):
                raise ValueError("expected a verified binary result")
            # Post-run accounting only. A final outcome cannot alter entries, quotes or risk
            # decisions, and results published after the cutoff cannot replace a mark.
            if at <= cutoff:
                status = "settled"
                adjusted = cash + position * Decimal(payout)
        result.append(
            dict(
                id=key,
                position=position,
                cash=cash,
                status=status,
                raw=raw,
                adjustment=adjusted - raw,
                adjusted=adjusted,
            )
        )
    return result


def timestamp(value):
    moment = datetime.fromisoformat(value)
    if moment.tzinfo is None:
        raise ValueError("include the timezone for every settlement and cutoff")
    return moment.timestamp()


def run(inventory, outcomes, cutoff, output):
    prices = {}
    with outcomes.open() as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if row["id"] in prices or not row["source"]:
                raise ValueError("duplicate or unsourced result")
            prices[row["id"]] = (timestamp(row["resolved_utc"]), Decimal(row["payout"]))
    with inventory.open() as f:
        rows = reconcile(csv.DictReader(f, delimiter="\t"), prices, timestamp(cutoff))
    if not rows:
        raise ValueError("no positions in inventory file")
    with output.open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=rows[0], delimiter="\t", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)
    for key in ["raw", "adjustment", "adjusted"]:
        print(key, sum(r[key] for r in rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("inventory", type=Path)
    parser.add_argument("outcomes", type=Path)
    parser.add_argument("cutoff")
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
