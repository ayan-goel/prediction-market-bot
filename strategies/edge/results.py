"""Fetch public terminal prices for the captured manifests, excluding late disclosures."""

import argparse
import json
import time
from collections import Counter
from datetime import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import requests


def iso(s):
    if not s:
        return 0
    value = datetime.fromisoformat(s)
    return round(value.timestamp() * 1e6) if value.tzinfo else 0


def resolved(venue, m):
    if venue == "K":
        value = {"yes": 1, "no": 0}.get(m.get("result"))
        if (
            m.get("status") != "finalized"
            or value is None
            or float(m.get("settlement_value_dollars") or -1) != value
        ):
            return
        return (
            "K:" + m["ticker"],
            iso(m.get("settlement_ts")),
            value,
            m.get("event_ticker", ""),
        )
    if not m.get("closed") or not (
        m.get("automaticallyResolved") or m.get("umaResolutionStatus") == "resolved"
    ):
        return
    tokens = json.loads(m.get("clobTokenIds") or "[]")
    prices = list(map(float, json.loads(m.get("outcomePrices") or "[]")))
    if len(tokens) == 2 and sorted(prices) == [0, 1]:
        return (
            "P:" + tokens[0],
            iso(m.get("closedTime")),
            int(prices[0]),
            (m.get("events") or [{}])[0].get("slug", m["slug"]),
        )


def collect(venue, keys, dest, cutoff):
    size = 115 if venue == "K" else 50
    session = requests.Session()
    session.headers["User-Agent"] = "prediction-market-bot/1 public research"
    counters = Counter()
    with dest.open("x") as out:
        for j in range(0, len(keys), size):
            ids = keys[j : j + size]
            for retry in range(5):
                try:
                    if venue == "K":
                        page = session.get(
                            "https://external-api.kalshi.com/trade-api/v2/markets",
                            params=dict(tickers=",".join(ids), limit=1000),
                            timeout=20,
                        )
                    else:
                        page = session.get(
                            "https://gamma-api.polymarket.com/markets",
                            params={
                                "clob_token_ids": ids,
                                "closed": "true",
                                "limit": 100,
                            },
                            timeout=20,
                        )
                    page.raise_for_status()
                    rows = page.json()["markets"] if venue == "K" else page.json()
                    break
                except requests.RequestException:
                    time.sleep(2**retry)
            else:
                counters["failed_requests"] += 1
                continue
            for m in rows:
                r = resolved(venue, m)
                if r and 0 < r[1] <= cutoff and r[0][2:] in ids:
                    print(*r, sep="\t", file=out)
                    counters["resolved"] += 1
            if not j % (size * 100):
                out.flush()
                print(venue, j, len(keys), dict(counters), flush=True)
            time.sleep(0.35 if venue == "K" else 0.12)
    print(venue, dict(counters))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("target", type=Path)
    p.add_argument("cutoff", type=int)
    p.add_argument("manifests", nargs="+", type=Path)
    args = p.parse_args()
    keys = {"P": set(), "K": set()}
    for path in args.manifests:
        for line in path.open():
            m = json.loads(line)
            if not m["main"]:
                continue
            # A bounded Gamma cohort avoids crawling unrelated long-dated markets. Apply
            # the same scheduled-end filter before trading, without consulting results.
            if m["id"][0] == "P" and not 1797520000 < m["expiry"] < 1797730000:
                continue
            keys[m["id"][0]].add(m["id"][2:])
    with ThreadPoolExecutor(2) as pool:
        jobs = [
            pool.submit(
                collect, v, sorted(ids), args.target / (v + ".tsv"), args.cutoff
            )
            for v, ids in keys.items()
        ]
        for job in jobs:
            job.result()
