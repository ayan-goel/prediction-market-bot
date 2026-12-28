"""Audit the saved decision and performance files independently of the estimator."""

import argparse
from decimal import Decimal, ROUND_CEILING
from math import isclose
from pathlib import Path
from collections import defaultdict

from weather.evaluate import read
from weather.study import FAMILY


def check(value, expected):
    if not isclose(float(value), float(expected), abs_tol=1e-8, rel_tol=1e-9):
        raise ValueError(f"amount mismatch {value} versus {expected}")


def pool_audit(fits):
    frozen = {}
    for r in fits:
        if (
            not 0 < int(r["issue"]) <= int(r["available"]) < int(r["decision"])
            or int(r["n"]) < 20
        ):
            raise ValueError("late forecast or insufficient history")
        if r["day"] >= "2026-07-01":
            key = (r["model"], r["series"])
            value = (r["n"], r["bias"], r["sd"])
            if frozen.setdefault(key, value) != value:
                raise ValueError("parameters changed inside holdout")


def cross_check(orders, trials, results):
    seen = set()
    totals = defaultdict(list)
    for r in orders:
        key = (r["model"], r["series"], r["day"])
        if (
            key in seen
            or int(r["entry"]) != int(r["decision"]) + 60
            or int(r["entry"]) >= int(r["settlement"])
        ):
            raise ValueError("duplicate or mistimed selection")
        seen.add(key)
        price = Decimal(str(r["price"]))
        unit = Decimal(".01") if r["day"] < "2026-05-28" else Decimal(".0001")
        debit = (5 * price + Decimal(".35") * price * (1 - price)).quantize(
            unit, rounding=ROUND_CEILING
        )
        # Verify the published side directly against resolved YES payouts, independently
        # of the high-temperature bin used by the scoring code.
        won = int(results[r["ticker"]]) == int(r["side"] == "yes")
        pnl = 5 * int(won) - debit
        check(r["pnl"], pnl)
        check(r["fees"], debit - 5 * price)
        check(r["capital"], debit)
        check(r["edge"], float(r["probability"]) - float(debit) / 5)
        for limit in (0.05, 0.10):
            if float(r["edge"]) + 1e-10 < limit:
                continue
            for mode in ("quote", "print"):
                field = "price_ok" if mode == "quote" else "print_ok"
                if str(r[field]) == "True":
                    totals[(r["model"], r["period"], limit, mode)].append(pnl)
    if len(trials) != 2 * FAMILY:
        raise ValueError("missing test")
    for row in trials:
        if row["method"] == "depth":
            if row["status"] != "unavailable":
                raise ValueError("unexpected depth evidence")
            continue
        values = totals[
            (row["model"], row["period"], float(row["threshold"]), row["method"])
        ]
        check(row["trades"], len(values))
        check(row["net"], sum(values))
        check(row["stress"], sum(values) - Decimal(".05") * len(values))


def verify(root):
    markets = read(root / "markets.tsv")
    prices = {r["ticker"]: r for r in markets}
    orders = read(root / "decisions.tsv")
    pool_audit(read(root / "fits.tsv"))
    for r in orders:
        b = prices[r["ticker"]]
        check(r["decision"], b["decision"])
        check(r["settlement"], b["settlement"])
        check(
            r["price"], float(b["ask"]) if r["side"] == "yes" else 1 - float(b["bid"])
        )
    cross_check(
        orders, read(root / "trials.tsv"), {k: v["yes"] for k, v in prices.items()}
    )
    highs = {(r["series"], r["day"]): int(r["actual"]) for r in markets}
    matched = set()
    for r in read(root / "climate.tsv"):
        key = (r["series"], r["day"])
        if key in highs:
            check(highs[key], r["high"])
            matched.add(key)
    print(
        len(matched),
        "distinct additional climate-report matches across",
        len(highs),
        "events",
    )
    print(len(orders), "decisions checked against payouts and indicative debits")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    verify(**vars(p.parse_args()))
