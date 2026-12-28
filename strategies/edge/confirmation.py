"""Frozen, forward confirmation and a clock-matched 15-minute crypto audit."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
import re

from edge.catalog import write
from edge.execution import UNIT, Trade, settle_trade, stats, order
from edge.runner import fallback, markets, groups, run, SPECS
from edge.rounds import next_round

FIRST = 1797655500
END = 1797667200
TAILS = ("favorite", "extreme_favorite", "short_longshot", "extreme_short")


def cohort(spec, label=""):
    if spec.key.startswith("K:"):
        match = re.match(r"K:KX([A-Z]+)15M-", spec.key)
        if match:
            return match[1], spec.expiry - 900
    else:
        match = re.fullmatch(r"([a-z]+)-updown-15m-(\d+) / Up", label)
        if match and int(match[2]) + 900 == spec.expiry:
            return match[1].upper(), int(match[2])
    return None


def compare_horizons(spec, ticks, outcome, cutoff):
    # Same forecast horizons as the archived candle experiment. Evaluate the first
    # eligible touch per rule. No resampling a failed order at a more convenient time.
    seen = set()
    for t in ticks:
        if not t.bid or spec.expiry * UNIT - t.us not in (
            600 * UNIT,
            300 * UNIT,
            60 * UNIT,
        ):
            continue
        mid = (t.bid + t.ask) / (2 * UNIT)
        for key, side, threshold in zip(
            TAILS, (1, 1, -1, -1), (0.9, 0.95, 0.1, 0.05), strict=True
        ):
            if key in seen or (mid - threshold) * side < -1e-10:
                continue
            seen.add(key)
            match = order(t, spec, side, "take")
            if not match:
                continue
            price, q, fee = match
            entry = Trade(
                key,
                str(spec.expiry),
                spec.key,
                side,
                q,
                price,
                fee,
                t.us + 250000,
                0,
                None,
                0,
            )
            pay = fallback(entry.entry, side, outcome, cutoff)
            yield settle_trade(entry, spec, *pay, True) if pay else entry


def forward(base):
    path = base / "live"
    out = base / "forward"
    files = [out / "K.tsv", out / "P.tsv"]
    verified = {}
    for f in files:
        for line in f.read_text().splitlines():
            key, at, win, _ = line.split("\t")
            verified[key] = (int(at), int(win))
    cutoff = END * UNIT
    specs = list(markets(path / "markets.jsonl"))
    labels = [
        json.loads(line)["label"]
        for line in (path / "markets.jsonl").read_text().splitlines()
    ]
    tails = defaultdict(list)
    audit = []
    for i, ticks in groups(out / "minute.gz"):
        spec = specs[i]
        info = cohort(spec, labels[i])
        if not info or not FIRST <= info[1] < FIRST + 12 * 900:
            continue
        outcome = verified.get(spec.key)
        for row in compare_horizons(spec, ticks, outcome, cutoff):
            venue = spec.key[0]
            tails[(venue, "all", row.strategy)].append(row)
            if info[0] in {"BTC", "ETH"}:
                tails[(venue, "BTC_ETH", row.strategy)].append(row)
            audit.append(dict(symbol=info[0], venue=venue, **row._asdict()))
    rows = []
    for v in ("K", "P"):
        for group in ("BTC_ETH", "all"):
            for name in TAILS:
                result = stats(tails[(v, group, name)], cutoff)
                del result["by_event"]
                rows.append(dict(venue=v, assets=group, strategy=name, **result))
    write(out / "horizons.tsv", rows)
    if audit:
        write(out / "entries.tsv", audit)
    print("clock-matched", len(audit), flush=True)
    # Apply exactly the data-dependent selections frozen on the development sample.
    training = json.loads((base / "train-trials/results.json").read_text())
    follow, filters = next_round(training, SPECS, 2)
    third, more = next_round(
        json.loads((base / "train-r2/results.json").read_text()), follow, 3
    )

    def variants(r, ideas):
        second = list(filters(r, ideas))
        return [*ideas, *second, *more(r, second)]

    run(
        path,
        out / "minute.gz",
        out / "trials",
        files,
        [base / "late-ref.tsv"],
        cutoff,
        {**SPECS, **follow, **third},
        extra=variants,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("base", type=Path)
    forward(**vars(parser.parse_args()))
