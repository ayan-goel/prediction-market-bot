"""Validate point-in-time inputs, score paired probabilities, and emit auditable trials."""

import argparse
import csv
from collections import defaultdict
from datetime import date
from decimal import Decimal
from itertools import chain
from math import isfinite, inf
from pathlib import Path
from statistics import fmean

import numpy as np

from weather.forecasts import SITES, START, END, clock
from weather.pricing import Bin, Event, Forecast, FROZEN, two_sided
from weather.study import MODELS, SOURCES, predict, evaluate, ledger


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write(path, rows):
    rows = list(rows)
    if not rows:
        raise ValueError(f"no evidence for {path.name}")
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w") as f:
        writer = csv.DictWriter(
            f, fieldnames=fields, delimiter="\t", lineterminator="\n", restval="NA"
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    k: (
                        "NA"
                        if v is None
                        else round(v, 10)
                        if isinstance(v, float)
                        else v
                    )
                    for k, v in row.items()
                }
            )


def event_from(rows):
    # Never let a market with missing prices disappear from the probability partition.
    # Only the individual order check may reject a bin for lack of an executable side.
    keys = {
        tuple(r[k] for k in ("series", "day", "decision", "settlement", "actual"))
        for r in rows
    }
    if len(keys) != 1 or len(rows) != 6 or len({r["ticker"] for r in rows}) != 6:
        raise ValueError("inconsistent city-day")
    series, day, t, settled, actual = keys.pop()
    day = date.fromisoformat(day)
    t, settled, actual = int(t), int(settled), int(actual)
    if not START <= day < END or t != clock(day, SITES[series])[1] or settled <= t + 60:
        raise ValueError("invalid decision or settlement")
    bins = []
    for r in rows:
        low = int(r["low"]) if r["low"] != "" else None
        high = int(r["high"]) if r["high"] != "" else None
        prices = [
            float(r[k]) if r[k] != "" else None
            for k in ("bid", "ask", "next_bid", "next_ask")
        ]
        if (
            any(p is not None and not 0 <= p <= 1 for p in prices)
            or float(r["rate"]) != 0.07
        ):
            raise ValueError("invalid quote or unverified fee")
        if int(r["yes"]) != int(
            (low is None or low <= actual) and (high is None or high >= actual)
        ):
            raise ValueError("payout mismatch")
        bins.append(Bin(r["ticker"], low, high, *prices, float(r["rate"])))
    bins.sort(key=lambda b: -inf if b.low is None else b.low)
    if (
        bins[0].low is not None
        or bins[-1].high is not None
        or any(a.high is None or b.low != a.high + 1 for a, b in zip(bins, bins[1:]))
        or any(
            b.high is not None and b.low is not None and b.high < b.low for b in bins
        )
    ):
        raise ValueError("non-exhaustive or overlapping partition")
    return Event(series, day, t, settled, actual, tuple(bins))


def forecasts(rows):
    by_day = defaultdict(dict)
    for row in rows:
        key = row["series"], date.fromisoformat(row["day"])
        series, day = key
        source = row["source"]
        v = Forecast(float(row["forecast"]), int(row["issued"]), int(row["available"]))
        if (
            source not in SOURCES
            or source in by_day[key]
            or not START <= day < END
            or not isfinite(v.high)
            or not 0 < v.issued <= v.available < clock(day, SITES[series])[1]
        ):
            raise ValueError("duplicate, unknown or late forecast")
        by_day[key][source] = v
    return by_day


def quote_scores(pred):
    e = pred.event
    if abs(sum(pred.probabilities) - 1) > 1e-9:
        raise ValueError("missing probability mass")
    for b, p in zip(e.bins, pred.probabilities, strict=True):
        if not two_sided(b.bid, b.ask):
            continue
        # Binary Brier scores are paired on the identical ticker and minute. Never
        # compare a model's easy subset with the full market's different population.
        mid = (b.bid + b.ask) / 2
        won = int(
            (b.low is None or e.actual >= b.low)
            and (b.high is None or e.actual <= b.high)
        )
        yield dict(
            period="train" if e.decision < FROZEN else "holdout",
            day=str(e.day),
            series=e.series,
            model=pred.source,
            ticker=b.ticker,
            p=p,
            mid=mid,
            won=won,
            model_loss=(won - p) ** 2,
            market_loss=(won - mid) ** 2,
        )


def reliability(rows):
    grouped = defaultdict(list)
    for r in rows:
        for price in ("p", "mid"):
            group = (r["period"], r["model"], price, min(9, int(r[price] * 10)))
            grouped[group].append(r)
    for (period, name, price, bin_id), rs in sorted(grouped.items()):
        yield dict(
            period=period,
            model=name,
            source=price,
            low=bin_id / 10,
            n=len(rs),
            forecast=fmean(r[price] for r in rs),
            observed=fmean(r["won"] for r in rs),
        )


def interval(diffs):
    # Resample whole local dates, keeping cities and correlated strikes together.
    # The fixed seed makes this descriptive interval repeatable. It is not a live gate.
    a = np.asarray(diffs)
    rng = np.random.default_rng(20261219)
    sample = rng.choice(a, size=(5000, len(a)), replace=True).mean(axis=1)
    return tuple(map(float, np.quantile(sample, [0.025, 0.975])))


def paired(rows):
    groups = defaultdict(lambda: defaultdict(list))
    for r in rows:
        groups[(r["period"], r["model"])][r["day"]].append(r)
    for (period, name), days in sorted(groups.items()):
        model = [fmean(r["model_loss"] for r in group) for group in days.values()]
        market = [fmean(r["market_loss"] for r in group) for group in days.values()]
        lo, hi = interval([x - y for x, y in zip(model, market, strict=True)])
        yield dict(
            period=period,
            model=name,
            days=len(days),
            n=sum(map(len, days.values())),
            model_brier=fmean(model),
            market_brier=fmean(market),
            difference=fmean(model) - fmean(market),
            lower=lo,
            upper=hi,
        )


def released(rows, metadata):
    def key(r):
        return (r["series"], r["day"], r["source"])

    proof = {key(r): int(r["last_modified"]) for r in metadata if r["verified"] == "1"}
    for row in rows:
        stamp = proof.get(key(row))
        if stamp is not None and int(row["issued"]) <= stamp < int(row["available"]):
            yield row


def run(root):
    # Only score a model run when every contributing forecast hour has a NOAA
    # source object predating the assumed publication deadline.
    grids = released(read(root / "grid.tsv"), read(root / "release.tsv"))
    inputs = forecasts(
        chain(grids, *(read(root / f"{s}.tsv") for s in ("mos", "blend", "nws")))
    )
    grouped = defaultdict(list)
    for row in read(root / "markets.tsv"):
        grouped[(row["series"], row["day"])].append(row)
    events = [event_from(rows) for rows in grouped.values()]
    volume = defaultdict(Decimal)
    complete = {
        (r["series_ticker"], r["target_date"])
        for r in read(root / "liquidity_coverage.tsv")
        if r["complete"] == "1"
    }
    for row in read(root / "liquidity.tsv"):
        side = row["taker_side"]
        key = (row["ticker"], side, float(row[f"{side}_price_dollars"]))
        volume[key] += Decimal(row["count_fp"])
    predictions = list(predict(events, inputs))
    if not set(p.source for p in predictions) <= set(MODELS):
        raise ValueError("unexpected model")
    rows = list(chain.from_iterable(map(quote_scores, predictions)))
    orders = [r for p in predictions if (r := evaluate(p, volume, complete))]
    write(
        root / "fits.tsv",
        (
            dict(
                day=str(p.event.day),
                series=p.event.series,
                model=p.source,
                issue=p.forecast.issued,
                available=p.forecast.available,
                decision=p.event.decision,
                forecast=p.forecast.high,
                n=p.fit.n,
                bias=p.fit.bias,
                sd=p.fit.sd,
            )
            for p in predictions
        ),
    )
    write(root / "paired.tsv", paired(rows))
    write(root / "calibration.tsv", reliability(rows))
    write(root / "decisions.tsv", orders)
    write(root / "trials.tsv", ledger(orders))
    print(
        len(events),
        "events",
        len(predictions),
        "calibrated city-days across models",
        len(orders),
        "proposals before thresholds",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    run(parser.parse_args().root)
