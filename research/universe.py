"""Daily market metadata. Discovery uses public GETs only, without signing credentials."""

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import requests

K = "https://external-api.kalshi.com/trade-api/v2"
P = "https://gamma-api.polymarket.com/markets/keyset"


def timestamp(value):
    return (
        int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp())
        if value
        else 0
    )


def kalshi(m, series):
    if m["ticker"].startswith(("KXMVE", "KXRFQ")):
        return None
    # Include quiet contracts if they have outstanding interest or displayed liquidity.
    if not any(
        float(m.get(k) or 0) > 0
        for k in (
            "volume_24h_fp",
            "open_interest_fp",
            "yes_bid_size_fp",
            "yes_ask_size_fp",
        )
    ):
        return None
    s = series.get(m["event_ticker"].split("-")[0], {})
    kind, mult = s.get("fee_type"), s.get("fee_multiplier")
    maker = None
    if kind in ("quadratic", "quadratic_with_combo_maker_fees"):
        maker = 0.0
    if kind == "quadratic_with_maker_fees" and mult is not None:
        maker = 0.0175 * float(mult)
    expiry = min(
        timestamp(m[k]) for k in ("close_time", "expected_expiration_time") if m.get(k)
    )
    return dict(
        id="K:" + m["ticker"],
        label=m["ticker"],
        expiry=expiry,
        minimum=1,
        maker=maker,
        taker=0.07 * float(mult) if mult is not None else None,
        volume=float(m.get("volume_24h_fp") or 0),
    )


def poly(m):
    if not (
        m.get("active")
        and not m.get("closed")
        and m.get("acceptingOrders")
        and m.get("enableOrderBook")
        and m.get("clobTokenIds")
    ):
        return None
    ids = m["clobTokenIds"]
    ids = json.loads(ids) if isinstance(ids, str) else ids
    if len(ids) != 2:
        return None
    outcomes = m.get("outcomes") or ["first"]
    if isinstance(outcomes, str):
        outcomes = json.loads(outcomes)
    schedule = m.get("feeSchedule") or {}
    return dict(
        id="P:" + ids[0],
        label=m["slug"] + " / " + outcomes[0],
        expiry=timestamp(m.get("endDate")),
        minimum=float(m.get("orderMinSize") or 5),
        maker=0.0,
        taker=schedule.get("rate") if m.get("feesEnabled") else 0,
        volume=float(m.get("volume24hr") or 0),
    )


def get(client, url, **params):
    for attempt in range(6):
        try:
            response = client.get(url, params=params, timeout=40)
            response.raise_for_status()
            return response.json()
        except requests.RequestException:
            if attempt == 5:
                raise
            time.sleep(2**attempt)


def discover(venue, recent=False):
    client = requests.Session()
    is_k = venue == "K"
    if is_k:
        series = {s["ticker"]: s for s in get(client, K + "/series")["series"]}
        url, params = (
            K + "/markets",
            dict(limit=1000, status="open", mve_filter="exclude"),
        )
    else:
        url, params = (
            P,
            dict(
                limit=100, active="true", closed="false", order="id", ascending="false"
            ),
        )
    seen, found = set(), {}
    for page in range(10000):
        response = get(client, url, **params)
        for m in response["markets"]:
            spec = kalshi(m, series) if is_k else poly(m)
            if spec:
                found[spec["id"]] = spec
        cursor = response.get("cursor" if is_k else "next_cursor")
        if page % 50 == 0:
            print(venue, page + 1, len(found), flush=True)
        if not cursor or (recent and page >= (3 if is_k else 19)):
            return list(found.values())
        if cursor in seen:
            raise ValueError("repeated cursor")
        seen.add(cursor)
        params["cursor" if is_k else "after_cursor"] = cursor
        time.sleep(0.30 if is_k else 0.05)
    raise RuntimeError("unbounded pagination")


def freeze(path, rows):
    # Index order is part of the compressed data format. Refreshes may only append.
    current = path.read_text() if path.exists() else ""
    seen = {json.loads(line)["id"] for line in current.splitlines()}
    tmp = path.with_suffix(".tmp")
    with tmp.open("w") as out:
        out.write(current)
        for row in rows:
            if row["id"] not in seen:
                seen.add(row["id"])
                print(
                    json.dumps(dict(row, main=not current), separators=(",", ":")),
                    file=out,
                )
    tmp.replace(path)
    print("universe", len(seen), flush=True)


def selected(rows, recent):
    # The initial feed follows every active Polymarket pair and every Kalshi single with
    # 24-hour prints. Watch new listings before their first print in the separate cohort.
    return [r for r in rows if recent or r["id"].startswith("P:") or r["volume"] > 0]


def refresh(path, recent=False):
    with ThreadPoolExecutor(2) as pool:
        halves = list(pool.map(lambda v: discover(v, recent), "KP"))
    for group in halves:
        group.sort(key=lambda m: (-m["volume"], m["id"]))
        if not group:
            raise ValueError("venue returned no markets")
    freeze(path, selected(halves[0] + halves[1], recent))


if __name__ == "__main__":
    from forward.deadline import arm
    arm()
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--recent", action="store_true")
    args = parser.parse_args()
    refresh(args.path, args.recent)
