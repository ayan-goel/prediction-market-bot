"""Add predeclared, short-lived binary contracts to a separate recording manifest."""

import argparse
import json
from pathlib import Path
import time
import requests
from universe import K, poly, timestamp

ASSETS = (
    "BTC",
    "ETH",
    "SOL",
    "XRP",
    "DOGE",
    "ADA",
    "BNB",
    "BCH",
    "HYPE",
    "TON",
    "NEAR",
    "ZEC",
)


def append(path, quotes):
    current = path.read_text() if path.exists() else ""
    seen = {json.loads(line)["id"] for line in current.splitlines()}
    tmp = path.with_suffix(".tmp")
    with tmp.open("w") as f:
        f.write(current)
        for r in quotes:
            if r and r["id"] not in seen:
                print(json.dumps(dict(r, main=True), separators=(",", ":")), file=f)
                seen.add(r["id"])
    tmp.replace(path)


def kalshi_contract(m, series, start):
    code = m["ticker"].split("-")[0]
    if (
        code not in {f"KX{c}15M" for c in ASSETS}
        or m.get("status") != "active"
        or timestamp(m["open_time"]) != start
        or timestamp(m["close_time"]) != start + 900
    ):
        return
    rule = series.get(code, {})
    if rule.get("fee_type") != "quadratic" or rule.get("fee_multiplier") is None:
        return
    return dict(
        id="K:" + m["ticker"],
        label=m["ticker"],
        minimum=1,
        expiry=start + 900,
        maker=0,
        taker=0.07 * float(rule["fee_multiplier"]),
        volume=float(m.get("volume_24h_fp") or 0),
    )


def poly_contract(m, start):
    if (
        m.get("slug") not in {f"{c.lower()}-updown-15m-{start}" for c in ASSETS}
        or timestamp(m.get("endDate")) != start + 900
    ):
        return
    outcomes = m.get("outcomes") or []
    if isinstance(outcomes, str):
        outcomes = json.loads(outcomes)
    rule = m.get("feeSchedule") or {}
    if outcomes != ["Up", "Down"] or (
        m.get("feesEnabled")
        and (rule.get("exponent") != 1 or not rule.get("takerOnly"))
    ):
        return
    return poly(m)


def collect(path, first, intervals):
    session = requests.Session()

    def get(url, **params):
        r = session.get(url, timeout=10, params=params)
        r.raise_for_status()
        return r.json()

    fees = {r["ticker"]: r for r in get(K + "/series")["series"]}
    for n in range(intervals):
        start = first + 900 * n
        # Fetch just after the scheduled open, never select assets by which side won.
        time.sleep(max(0, start + 4 - time.time()))
        if time.time() > start + 240:
            continue
        markets = []
        for asset in ASSETS:
            try:
                ms = get(K + "/markets", status="open", series_ticker=f"KX{asset}15M")[
                    "markets"
                ]
                markets.extend(kalshi_contract(m, fees, start) for m in ms)
            except requests.RequestException:
                print("unavailable", asset, start, flush=True)
            time.sleep(0.35)
        try:
            rows = get(
                "https://gamma-api.polymarket.com/markets",
                limit=100,
                slug=[f"{a.lower()}-updown-15m-{start}" for a in ASSETS],
            )
            markets.extend(poly_contract(m, start) for m in rows)
        except requests.RequestException:
            print("unavailable Gamma", start, flush=True)
        append(path, markets)
        print("quarter", n + 1, start, sum(bool(r) for r in markets), flush=True)


if __name__ == "__main__":
    from forward.deadline import arm
    arm()
    p = argparse.ArgumentParser()
    p.add_argument("path", type=Path)
    p.add_argument("first", type=int)
    p.add_argument("intervals", type=int)
    collect(**vars(p.parse_args()))
