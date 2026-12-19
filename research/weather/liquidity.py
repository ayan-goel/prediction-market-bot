"""Collect post-decision public prints. Observed trades cannot establish depth or priority."""

import argparse
from datetime import date, datetime, time, timedelta, timezone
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


def collect_window(at, series, fetch):
    # Pad both boundaries, then enforce the inclusive interval at trade precision.
    start = int(at.timestamp())
    params = dict(min_ts=start, max_ts=start + 61, limit=1000, is_block_trade="false", cursor="")
    first, last = at + timedelta(seconds=1), at + timedelta(seconds=60)
    day = f"26{['MAY', 'JUN', 'JUL'][at.month - 5]}{at.day:02d}"
    prefixes = tuple(f"{s}-{day}-" for s in series)
    seen = set()
    trades = []
    while True:
        if params["cursor"] in seen:
            raise ValueError("repeated cursor")
        seen.add(params["cursor"])
        page = fetch(params)
        for trade in page["trades"]:
            if not trade["ticker"].startswith(prefixes) or trade["is_block_trade"] is not False:
                continue
            if first <= datetime.fromisoformat(trade["created_time"]) <= last:
                trades.append(trade)
        cursor = page["cursor"]
        if not isinstance(cursor, str) or (cursor and not page["trades"]):
            raise ValueError("invalid historical trades page")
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    download(parser.parse_args().cache)
