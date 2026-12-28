"""Pre-game lead-lag controls on one-to-one matchups. Never assume a hedge."""

import argparse
import gzip
import json
from collections import Counter, defaultdict
from pathlib import Path

from edge.runner import markets, run_market, MINUTE
from edge.execution import Tick, stats, UNIT

META = {}
for venue in ("K", "P"):
    for kind in ("lead", "gap"):
        for style in ("take", "make"):
            exchange = "Kalshi" if venue == "K" else "Polymarket"
            other = "Polymarket" if venue == "K" else "Kalshi"
            condition = (
                "moves by at least 3¢ while the follower moves at most 1¢ over one minute"
                if kind == "lead"
                else "is at least 3¢ away at the midpoint"
            )
            META[f"{kind}_{venue.lower()}_{style}"] = (
                f"{exchange} may lag {other} in equivalent pregame sports contracts.",
                f"{style.title()} on {exchange} when {other} {condition}. Follow the move or fade the gap, then seek an exit after a minute.",
                "Only one venue is traded. News or different resolution rules can explain a persistent gap.",
                "Repeat with exchange clocks and independent matchups.",
            )


def direction(mid, old, other, previous):
    result = []
    if (
        old is not None
        and previous is not None
        and abs(other - previous) >= 0.03 - 1e-10
        and abs(mid - old) <= 0.01 + 1e-10
    ):
        result.append("lead")
    if abs(other - mid) >= 0.03 - 1e-10:
        result.append("gap")
    return tuple(result)


def run(root, grid, mapping, output, cutoff):
    specs = list(markets(root / "markets.jsonl"))
    pairs = {}
    for row in mapping.read_text().splitlines():
        name, _, cluster, _, end, legs = row.split()
        if not name.endswith("_k"):
            continue
        k, p = (int(x[1:]) for x in legs.split(","))
        deadline = min(int(end), specs[k].expiry * UNIT, specs[p].expiry * UNIT)
        if k in pairs or p in pairs:
            raise ValueError("nonunique correspondence")
        pairs[k] = (p, deadline, cluster)
        pairs[p] = (k, deadline, cluster)
    sampled = defaultdict(list)
    with gzip.open(grid, "rb") as src:
        next(src)
        for line in src:
            us, index, _ = line.split(b"\t", 2)
            i = int(index)
            if i in pairs and int(us) <= pairs[i][1] + 6 * MINUTE:
                sampled[i].append(Tick(*map(int, line.split())))
    trades = defaultdict(list)
    attempts = Counter()
    for i, (j, deadline, cluster) in pairs.items():
        m = specs[i]._replace(cluster=cluster)
        if m.minimum > 5 or m.taker is None or m.maker is None:
            continue
        linked = {t.us: t for t in sampled[j] if t.bid}

        def signals(r):
            t = r["us"]
            if t >= deadline or t not in linked:
                return
            o = linked[t]
            lag = linked.get(t - MINUTE)
            mid = (o.bid + o.ask) / (2 * UNIT)
            prev = (
                (lag.bid + lag.ask) / (2 * UNIT)
                if lag and lag.generation == o.generation
                else None
            )
            for kind in direction(r["mid"], r["prev_mid"], mid, prev):
                side = 1 if mid > (prev if kind == "lead" else r["mid"]) else -1
                for style in ("make", "take"):
                    yield f"{kind}_{m.key[0].lower()}_{style}", side, style

        run_market(
            m,
            sampled[i],
            None,
            [],
            cutoff,
            signals,
            lambda trade: trades[trade.strategy].append(trade),
            attempts,
            False,
        )
    data = {k: dict(attempts=attempts[k], **stats(trades[k], cutoff)) for k in META}
    output.write_text(json.dumps(data))
    print(len(pairs) // 2, "pairs evaluated")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for key in ("root", "grid", "mapping", "output"):
        p.add_argument(key, type=Path)
    p.add_argument("cutoff", type=int)
    run(**vars(p.parse_args()))
