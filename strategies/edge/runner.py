"""Replay independent paper portfolios from a fixed minute grid."""

import argparse
import gzip
import json
import re
from bisect import bisect_right
from collections import Counter, defaultdict
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryFile

from edge import micro
from edge.execution import (
    Spec,
    Tick,
    Trade,
    UNIT,
    cost,
    exit_price,
    order,
    settle_trade,
    stats,
)

MINUTE = 60 * UNIT
LONG = {
    "favorite": "Buy YES at a midpoint of at least 90¢",
    "short_longshot": "Buy NO at a YES midpoint of at most 10¢",
    "extreme_favorite": "Buy YES at 95¢ or above",
    "extreme_short": "Buy NO when YES is at most 5¢",
    "last_hour": "Buy either favorite with at most an hour remaining",
    "earlier": "Buy either favorite with more than an hour remaining",
    "lottery": "Buy YES when YES is at most 10¢",
    "fade_favorite": "Buy NO when YES is at least 90¢",
    "poly_favorite": "Buy the favorite on Polymarket",
    "kalshi_favorite": "Buy the favorite on Kalshi",
}
REFS = {
    "sports": "pregame sportsbook consensus",
    "weather": "NWS forecast",
    "inflation": "Cleveland Fed nowcast",
    "rates": "Fed funds futures",
    "oil": "WTI futures model",
    "yield": "Treasury yield proxy",
    "ingame": "reconstructed score and clock model",
}
SPECS = dict(micro.STRATEGIES)
for name, method in LONG.items():
    SPECS[name] = (
        "A persistent calibration bias could remain after crossing the spread.",
        method
        + " and hold to settlement. Use a 90¢ favorite threshold unless specified.",
        "Only a verified binary resolution realizes P&L. Unresolved positions keep their collateral at risk.",
        "Require a new settlement cohort with different events and a positive result after the extra cost.",
    )
for name, source in REFS.items():
    for style in ("take", "make"):
        SPECS[f"{style}_{name}"] = (
            f"The book may lag the {source}.",
            ("Cross" if style == "take" else "Join")
            + " when the estimated advantage over the touch exceeds 2¢ after entry fees. Seek an exit after five minutes.",
            "The reference is a model. A gap can reflect different settlement rules or stale inputs.",
            "Repeat with independently timestamped estimates and different events.",
        )


def fallback(entry, side, resolution, cutoff):
    if resolution and entry < resolution[0] <= cutoff:
        return resolution[0], resolution[1] if side == 1 else 1 - resolution[1]
    return None


def quote_signal(r, m, ref, allow_hold):
    mid = r["mid"]
    ttl = r["ttl"]
    if allow_hold and ttl is not None and ttl > 0:
        if mid >= 0.9 - 1e-10:
            yield "favorite", 1, "hold"
            yield "fade_favorite", -1, "hold"
        if mid <= 0.1 + 1e-10:
            yield "short_longshot", -1, "hold"
            yield "lottery", 1, "hold"
        if mid >= 0.95 - 1e-10:
            yield "extreme_favorite", 1, "hold"
        if mid <= 0.05 + 1e-10:
            yield "extreme_short", -1, "hold"
        if abs(mid - 0.5) >= 0.4 - 1e-10:
            side = 1 if mid > 0.5 else -1
            yield ("last_hour" if ttl <= 3600 else "earlier"), side, "hold"
            yield (
                ("kalshi_favorite" if r["venue"] == "K" else "poly_favorite"),
                side,
                "hold",
            )
    if ref:
        _, _, fair, source = ref
        family = {
            "nyc_nws": "weather",
            "cpi_nowcast": "inflation",
            "fed": "rates",
            "wti": "oil",
            "yield_proxy": "yield",
        }.get(source, "ingame" if source.startswith("ingame") else "sports")
        side = 1 if fair > mid else -1
        for style in ("take", "make"):
            p = r["ask"] if style == "take" else r["bid"]
            if side < 0:
                p = 1 - (r["bid"] if style == "take" else r["ask"])
            if (
                abs(fair - mid) > 1e-9
                and (fair if side > 0 else 1 - fair)
                - p
                - cost(m, p, 5, style == "make") / 5
                >= 0.02
            ):
                yield f"{style}_{family}", side, style


def features(t, times, m):
    b, a = t.bid / UNIT, t.ask / UNIT
    old = times.get(t.us - MINUTE)
    far = times.get(t.us - 5 * MINUTE)
    if old and (old.generation != t.generation or not old.bid):
        old = None
    if far and (far.generation != t.generation or not far.bid):
        far = None
    return dict(
        us=t.us,
        venue=m.key[0],
        bid=b,
        ask=a,
        bq=t.bq / UNIT,
        aq=t.aq / UNIT,
        mid=(b + a) / 2,
        spread=a - b,
        buy=t.buy / UNIT,
        sell=t.sell / UNIT,
        ttl=m.expiry - t.us / UNIT if m.expiry else None,
        prev_mid=(old.bid + old.ask) / (2 * UNIT) if old else None,
        prev_bid=old.bid / UNIT if old else None,
        prev_ask=old.ask / UNIT if old else None,
        prev_bq=old.bq / UNIT if old else None,
        prev_aq=old.aq / UNIT if old else None,
        mid5=(far.bid + far.ask) / (2 * UNIT) if far else None,
    )


def run_market(
    m, ticks, outcome, refs, cutoff, signal, emit, attempts, hold=True, extra=None
):
    times = {t.us: t for t in ticks}
    busy = {}
    opened = set()
    stamps = [x[0] for x in refs]
    for t in ticks:
        if not t.bid or t.us + 30 * UNIT > cutoff:
            continue
        if outcome and outcome[0] <= t.us:
            continue
        r = features(t, times, m)
        if r["ttl"] is not None and r["ttl"] <= 0:
            continue
        j = bisect_right(stamps, t.us) - 1
        ref = refs[j] if j >= 0 and refs[j][1] > t.us else None
        ideas = list(signal(r))
        ideas.extend(quote_signal(r, m, ref, hold))
        if extra:
            ideas = list(extra(r, ideas))
        for name, side, style in ideas:
            if name in opened or busy.get(name, 0) >= t.us:
                continue
            is_hold = style == "hold"
            horizon = 5 if name.split("__")[0].split("_", 1)[-1] in REFS else 1
            if not is_hold and t.us + horizon * MINUTE + 250000 > cutoff:
                continue
            attempts[name] += 1
            match = order(t, m, side, "take" if is_hold else style)
            if not match:
                continue
            p, q, fee = match
            # Full collateral from arrival, including passive queue time. One active
            # position per market per policy. Subsequent signals cannot reuse those units.
            tr = Trade(
                name, m.cluster, m.key, side, q, p, fee, t.us + 250000, 0, None, 0
            )
            if is_hold:
                opened.add(name)
            payout = fallback(tr.entry, side, outcome, cutoff)
            if outcome and tr.entry >= outcome[0]:
                continue
            if not is_hold and q >= m.minimum:
                for lag in range(horizon, horizon + 5):
                    stamp = t.us + lag * MINUTE
                    end = stamp + 250000
                    if end > cutoff or (payout and end >= payout[0]):
                        break
                    if m.expiry and end > m.expiry * UNIT:
                        break
                    next_tick = times.get(stamp)
                    if next_tick and (px := exit_price(next_tick, side, q)) is not None:
                        tr = settle_trade(tr, m, end, px)
                        break
            if tr.pnl is None and payout:
                tr = settle_trade(tr, m, *payout, True)
            busy[name] = tr.end or cutoff
            emit(tr)


def cluster(m):
    # Pool strikes on one event. Include a league-independent team/date key for
    # related sports props where the Kalshi event suffix supplies the same matchup.
    if m["id"].startswith("K:"):
        parts = m["id"][2:].split("-")
        return parts[1] if len(parts) > 1 else parts[0]
    slug = m["label"].split(" / ")[0]
    match = re.match(r"(.+?-20\d\d-\d\d-\d\d)", slug)
    return match[1] if match else slug


def markets(path):
    for line in path.open():
        m = json.loads(line)
        yield Spec(
            m["id"], cluster(m), "", m["expiry"], m["taker"], m["maker"], m["minimum"]
        )


def groups(path):
    # Partition on manifest index to bound memory without reading either raw tape twice.
    with ExitStack() as stack:
        files = [stack.enter_context(TemporaryFile()) for _ in range(64)]
        with gzip.open(path, "rb") as src:
            next(src)
            for line in src:
                files[int(line.split(b"\t", 2)[1]) % len(files)].write(line)
        for f in files:
            f.seek(0)
            block = defaultdict(list)
            for line in f:
                t = Tick(*map(int, line.split()))
                block[t.index].append(t)
            for key, rows in block.items():
                yield key, rows


def read_trades(path):
    if path.exists():
        with gzip.open(path, "rt") as f:
            for line in f:
                s, k, m, d, q, p, fee, t, e, g, x = line.rstrip().split("\t")
                yield Trade(
                    s,
                    k,
                    m,
                    int(d),
                    float(q),
                    float(p),
                    float(fee),
                    int(t),
                    int(e),
                    None if g == "NA" else float(g),
                    float(x),
                )


def run(
    root,
    grid,
    output,
    outcomes,
    references,
    cutoff,
    meta=None,
    signal=micro.signals,
    extra=None,
):
    output.mkdir()
    specs = list(markets(root / "markets.jsonl"))
    resolutions = {}
    for file in outcomes:
        for line in file.read_text().splitlines():
            key, t, value, event = line.split("\t")
            resolutions[key] = (int(t), int(value))
    ref = defaultdict(list)
    for f in references:
        for line in f.read_text().splitlines():
            t, until, key, p, src, n = line.split()
            ref[key].append((int(t), int(until), float(p), src))
    for v in ref.values():
        v.sort()
    attempts = Counter()
    files = {}
    with ExitStack() as stack:

        def emit(tr):
            if tr.strategy not in files:
                files[tr.strategy] = stack.enter_context(
                    gzip.open(output / (tr.strategy + ".gz"), "wt", compresslevel=1)
                )
            files[tr.strategy].write(
                "\t".join(str(v) if v is not None else "NA" for v in tr) + "\n"
            )

        for i, ticks in groups(grid):
            m = specs[i]
            if m.taker is None or m.maker is None or m.minimum > 5:
                continue
            hold = m.key.startswith("K:") or 1797520000 < m.expiry < 1797730000
            run_market(
                m,
                ticks,
                resolutions.get(m.key),
                ref[m.key],
                cutoff,
                signal,
                emit,
                attempts,
                hold,
                extra,
            )
    result = {}
    for name in meta or SPECS:
        result[name] = dict(
            attempts=attempts[name],
            **stats(read_trades(output / (name + ".gz")), cutoff),
        )
    (output / "results.json").write_text(json.dumps(result))
    print(len(result), "variants", sum(v["trades"] for v in result.values()), "entries")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for k in ("root", "grid", "output"):
        p.add_argument(k, type=Path)
    p.add_argument("cutoff", type=int)
    p.add_argument("--outcomes", nargs="+", type=Path, default=[])
    p.add_argument("--references", nargs="+", type=Path, default=[])
    run(**vars(p.parse_args()))
