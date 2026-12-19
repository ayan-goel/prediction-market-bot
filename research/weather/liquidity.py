"""Collect post-decision public prints. Observed trades cannot establish depth or priority."""

import argparse
import csv
from datetime import date, datetime, time, timezone
from decimal import Decimal
import json
from pathlib import Path
import sys
import time as clock
from zoneinfo import ZoneInfo

import requests

URL = "https://api.elections.kalshi.com/trade-api/v2/historical/trades"
ZONES = {
    "America/New_York": ("KXHIGHNY", "KXHIGHPHIL", "KXHIGHMIA"),
    "America/Chicago": ("KXHIGHCHI", "KXHIGHAUS"),
    "America/Denver": ("KXHIGHDEN",),
    "America/Los_Angeles": ("KXHIGHLAX",),
}


def windows():
    # Pool contemporaneous cities so the market-wide request serves all their bins.
    for month, days in ((7, 31), (5, 31), (6, 30)):
        for day in range(1, days + 1):
            for zone, series in ZONES.items():
                local = datetime.combine(date(2026, month, day), time(9), ZoneInfo(zone))
                yield local.astimezone(timezone.utc), series


def event_prefixes(at, series):
    # Every study city's 09:00 falls on the same UTC date. Avoid locale-specific month names.
    month = {5: "MAY", 6: "JUN", 7: "JUL"}[at.month]
    day = f"{at:%y}{month}{at.day:02d}"
    return tuple(f"{s}-{day}-" for s in series)


def in_window(trade, at, prefixes):
    if not trade["ticker"].startswith(prefixes):
        return False
    if not isinstance(trade["is_block_trade"], bool):
        raise ValueError("unknown block trade status")
    elapsed = datetime.fromisoformat(trade["created_time"]) - at
    return not trade["is_block_trade"] and 1 <= elapsed.total_seconds() <= 60


def collect_window(at, series, fetch):
    # Pad both boundaries, then enforce the inclusive interval at trade precision.
    start = int(at.timestamp())
    params = dict(min_ts=start, max_ts=start + 61, limit=1000, is_block_trade="false", cursor="")
    prefixes = event_prefixes(at, series)
    seen = set()
    trades = []
    while True:
        if params["cursor"] in seen:
            raise ValueError("repeated cursor")
        seen.add(params["cursor"])
        page = fetch(params)
        cursor = page["cursor"]
        if not isinstance(cursor, str) or not isinstance(page["trades"], list):
            raise ValueError("invalid historical trades page")
        if cursor and not page["trades"]:
            raise ValueError("invalid historical trades page")
        trades.extend(t for t in page["trades"] if in_window(t, at, prefixes))
        if not cursor:
            return {"at": at.isoformat(), "pages": len(seen), "trades": trades}
        params["cursor"] = cursor


def download(cache):
    cache.mkdir(parents=True, exist_ok=True)
    next_call = 0.0

    def fetch(params):
        nonlocal next_call
        for attempt in range(5):
            # Share the public endpoint with other collectors, including on retries.
            clock.sleep(max(0, next_call - clock.monotonic()))
            next_call = clock.monotonic() + 0.7
            try:
                response = session.get(URL, params=params, timeout=30)
                response.raise_for_status()
                return response.json()
            except requests.RequestException as exc:
                if attempt == 4:
                    raise
                delay = 2 ** (attempt + 1)
                if exc.response is not None:
                    if exc.response.status_code == 429:
                        retry = exc.response.headers.get("Retry-After", "")
                        delay = max(10 * delay, int(retry) if retry.isdigit() else 0)
                    elif exc.response.status_code < 500:
                        raise
                clock.sleep(delay)

    with requests.Session() as session:
        for at, series in windows():
            path = cache / at.strftime("%Y%m%dT%HZ.json")
            if path.exists():
                continue
            try:
                result = collect_window(at, series, fetch)
            except (requests.RequestException, ValueError, KeyError) as exc:
                print(at, exc, file=sys.stderr, flush=True)
                if isinstance(exc, requests.HTTPError) and exc.response.status_code < 500:
                    raise
                continue
            # Only a terminal cursor can publish a window, including one with zero prints.
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(result))
            tmp.replace(path)
            print(at, result["pages"], len(result["trades"]), flush=True)


FIELDS = (
    "target_date", "series_ticker", "ticker", "created_time", "taker_side",
    "yes_price_dollars", "no_price_dollars", "count_fp", "trade_id",
)


def print_row(at, trade):
    side = trade["taker_outcome_side"]
    book_side = {"yes": "bid", "no": "ask"}.get(side)
    yes = Decimal(trade["yes_price_dollars"])
    no = Decimal(trade["no_price_dollars"])
    count = Decimal(trade["count_fp"])
    # A disagreement about the aggressor or complement would assign size to the wrong offer.
    if (
        not trade["trade_id"]
        or not book_side
        or trade["taker_book_side"] != book_side
        or not count.is_finite()
        or count <= 0
        or not 0 < yes < 1
        or yes + no != 1
    ):
        raise ValueError(f"invalid trade {trade['trade_id']}")
    return {
        "target_date": at.date().isoformat(),
        "series_ticker": trade["ticker"].split("-", 1)[0],
        "taker_side": side,
        "ticker": trade["ticker"],
        "created_time": trade["created_time"],
        "yes_price_dollars": trade["yes_price_dollars"],
        "no_price_dollars": trade["no_price_dollars"],
        "count_fp": trade["count_fp"],
        "trade_id": trade["trade_id"],
    }


def export(cache, out):
    coverage = []
    prints = {}
    for at, series in sorted(windows()):
        path = cache / at.strftime("%Y%m%dT%HZ.json")
        complete = path.exists()
        coverage.extend((s, at.date(), int(complete)) for s in series)
        if not complete:
            continue
        batch = json.loads(path.read_text())
        if batch["at"] != at.isoformat() or batch["pages"] < 1:
            raise ValueError(f"invalid batch {path}")
        prefixes = event_prefixes(at, series)
        for trade in batch["trades"]:
            if not in_window(trade, at, prefixes):
                raise ValueError(f"out-of-window trade in {path}")
            row = print_row(at, trade)
            # Repeated IDs at a page boundary are one execution. Never combine conflicting copies.
            if prints.setdefault(row["trade_id"], row) != row:
                raise ValueError(f"conflicting trade {row['trade_id']}")

    out.mkdir(parents=True, exist_ok=True)
    with (out / "liquidity.tsv").open("w", newline="") as file:
        writer = csv.DictWriter(file, FIELDS, delimiter="\t", lineterminator="\n")
        writer.writeheader()

        def sort_key(row):
            return datetime.fromisoformat(row["created_time"]), row["trade_id"]

        writer.writerows(sorted(prints.values(), key=sort_key))
    with (out / "liquidity_coverage.tsv").open("w", newline="") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow(("series_ticker", "target_date", "complete"))
        writer.writerows(coverage)


def proxy_volume(prints, ticker, side, limit_dollars):
    """Sum exact-price prints from liquidity.tsv for a separately verified complete window."""
    side = side.lower()
    price = Decimal(str(limit_dollars))
    if side not in ("yes", "no") or not 0 < price < 1:
        raise ValueError("expected yes/no and a limit in dollars between 0 and 1")
    # Pool fractional size only for trades taking the same offer, without assuming priority.
    counts = (
        Decimal(row["count_fp"])
        for row in prints
        if row["ticker"] == ticker
        and row["taker_side"] == side
        and Decimal(row[f"{side}_price_dollars"]) == price
    )
    return sum(counts, Decimal(0))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("--out", type=Path, help="Write prints and coverage TSVs here")
    parser.add_argument("--offline", action="store_true", help="Use only complete cached windows")
    args = parser.parse_args()
    if not args.offline:
        download(args.cache)
    if args.out:
        export(args.cache, args.out)
