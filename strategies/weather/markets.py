"""Reconstruct the fixed NWS daily-high sample from public Kalshi and IEM archives."""

import argparse
import csv
import json
import math
import sys
import time
from collections import defaultdict
from datetime import date, datetime, time as civil_time, timedelta
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

import requests


# Bind the rule's place name to the event's CLI link. City-only descriptions
# (especially Denver) are insufficient to identify a station on their own.
SITES = {
    "KXHIGHNY": ("KNYC", "OKX", "New_York", "in Central Park, New York"),
    "KXHIGHCHI": ("KMDW", "LOT", "Chicago", "at Chicago Midway, IL"),
    "KXHIGHPHIL": ("KPHL", "PHI", "New_York", "at Philadelphia International Airport"),
    "KXHIGHMIA": ("KMIA", "MFL", "New_York", "at Miami International Airport"),
    "KXHIGHAUS": ("KAUS", "EWX", "Chicago", "in Austin Bergstrom"),
    "KXHIGHDEN": ("KDEN", "BOU", "Denver", "in Denver, CO"),
    "KXHIGHLAX": ("KLAX", "LOX", "Los_Angeles", "in Los Angeles Airport, CA"),
}
DAYS = [date(2026, 5, 1) + timedelta(days=i) for i in range(92)]


def decision(series, day):
    zone = ZoneInfo("America/" + SITES[series][2])
    return int(datetime.combine(day, civil_time(9), zone).timestamp())


def event_id(series, day):
    return f"{series}-{day.strftime('%y%b%d').upper()}"


def bounds(m):
    # Tails are strict while the two-degree interior ranges include both ends.
    a, b = m.get("floor_strike"), m.get("cap_strike")
    if m["strike_type"] == "less" and a is None and isinstance(b, int):
        return None, b - 1, f"T{b}", f"less than {b}"
    if m["strike_type"] == "greater" and b is None and isinstance(a, int):
        return a + 1, None, f"T{a}", f"greater than {a}"
    if m["strike_type"] == "between" and isinstance(a, int) and b == a + 1:
        return a, b, f"B{a}.5", f"between {a}-{b}"
    raise ValueError("unexpected strike")


def primary_rule(series, day, words):
    place = SITES[series][3]
    report = "the National Weather Service's Climatological Report (Daily)"
    if series == "KXHIGHCHI":
        terms = f", is {words}° according to {report}"
    else:
        terms = f" as reported by {report}, is {words}°"
    return (
        f"If the highest temperature recorded {place} for {day:%B %d, %Y}"
        f"{terms}, then the market resolves to Yes."
    )


def verify(series, day, event, markets, obs):
    """Reject an entire event if any contract, outcome or NWS source disagrees."""
    key = event_id(series, day)
    station, office, _, _ = SITES[series]
    sources = event["settlement_sources"]
    source_url = f"https://forecast.weather.gov/product.php?site={office}&product=CLI&issuedby={station[1:]}"
    if (
        event["series_ticker"] != series or event["event_ticker"] != key
        or not event["mutually_exclusive"] or len(markets) != 6
        or len(sources) != 1 or sources[0]["url"] != source_url
        or not sources[0]["name"].startswith("NWS Climatological Report")
        or event.get("fee_type_override") is not None
        or event.get("fee_multiplier_override") is not None
    ):
        raise ValueError("ineligible event, source or fee override")

    # KXHIGHNY-26JUN23-T78 has a blank value. The high is event-wide, so require
    # agreement of the other five, the independent CLI archive and all six payouts.
    highs = [Decimal(m["expiration_value"]) for m in markets if m["expiration_value"]]
    if (
        len(highs) < 5 or len(set(highs)) != 1 or not highs[0].is_finite()
        or highs[0] != int(highs[0]) or highs[0] != obs["high"]
        or obs["station"] != station or obs["valid"] != day.isoformat()
        or f"CLI{station[1:]}" not in obs["product"].split("-")
    ):
        raise ValueError("missing, fractional or inconsistent daily high")
    actual = int(highs[0])
    when = decision(series, day)
    rows = []
    for m in markets:
        low, high, suffix, words = bounds(m)
        yes = int((low is None or actual >= low) and (high is None or actual <= high))
        opened, closed, settled = (
            datetime.fromisoformat(m[k]) for k in ("open_time", "close_time", "settlement_ts")
        )
        if (
            m["event_ticker"] != key or m["ticker"] != f"{key}-{suffix}"
            or m["rules_primary"] != primary_rule(series, day, words)
            or "NWS Climatological Report (Daily)" not in m["rules_secondary"]
            or m["market_type"] != "binary" or m["status"] != "finalized"
            or m["result"] != ("yes" if yes else "no")
            or Decimal(m["settlement_value_dollars"]) != yes
            or any(t.tzinfo is None for t in (opened, closed, settled))
            or not opened.timestamp() < when
            or not when + 60 <= closed.timestamp() <= settled.timestamp()
        ):
            raise ValueError(f"unverified rules, timing or payout for {m['ticker']}")
        # Round upward so a training cutoff cannot expose a label prematurely.
        rows.append(dict(
            series=series, day=day.isoformat(), ticker=m["ticker"], decision=when,
            settlement=math.ceil(settled.timestamp()), low=low, high=high, actual=actual, yes=yes,
        ))

    rows.sort(key=lambda r: r["low"] if r["low"] is not None else -math.inf)
    if (
        rows[0]["low"] is not None or rows[-1]["high"] is not None
        or any(a["high"] is None or a["high"] + 1 != b["low"] for a, b in zip(rows, rows[1:]))
        or sum(r["yes"] for r in rows) != 1
        or len({r["settlement"] for r in rows}) != 1
    ):
        raise ValueError("incomplete partition or conflicting settlements")
    return rows


KALSHI = "https://api.elections.kalshi.com/trade-api/v2"
IEM = "https://mesonet.agron.iastate.edu/json/cli.py"
PRICES = ("bid", "ask", "next_bid", "next_ask")
FIELDS = "series day ticker decision settlement low high actual yes".split() + [*PRICES, "rate"]


class Archive:
    """Use one cache directory per frozen study, keeping the original JSON bytes."""

    def __init__(self, root, session, offline):
        self.root = root
        self.session = session
        self.offline = offline
        self.next_request = 0

    def get(self, name, path, **params):
        file = self.root / (name + ".json")
        if self.offline or file.exists():
            return json.loads(file.read_bytes())
        url = IEM if path == IEM else KALSHI + path
        for attempt in range(5):
            # Share one rate limit across series. Back off transient failures
            # rather than interpreting a failed request as a missing minute.
            time.sleep(max(0, self.next_request - time.monotonic()))
            self.next_request = time.monotonic() + 0.54
            try:
                response = self.session.get(url, params=params, timeout=15)
                response.raise_for_status()
                payload = response.json()
            except requests.RequestException as exc:
                failed = exc.response
                transient = failed is None or failed.status_code >= 500 or failed.status_code == 429
                if attempt == 4 or not transient:
                    raise
                delay = failed.headers.get("Retry-After", "") if failed is not None else ""
                time.sleep(max(2 ** (attempt + 1), int(delay) if delay.isdigit() else 0))
                continue
            file.parent.mkdir(parents=True, exist_ok=True)
            tmp = file.with_suffix(".tmp")
            tmp.write_bytes(response.content)
            tmp.replace(file)
            return payload


def taker_rate(series, info, changes):
    # The published base schedule is valid here only for unchanged 1x quadratic
    # series. A different history needs an explicit effective-date reconstruction.
    if (
        info["ticker"] != series or info["fee_type"] != "quadratic"
        or info["fee_multiplier"] != 1 or changes != []
    ):
        raise ValueError(f"review fee history for {series}")
    return "0.07"


def quotes(ticker, when, payload):
    if payload["ticker"] != ticker:
        raise ValueError(f"wrong historical candles for {ticker}")
    closes = {}
    for candle in payload["candlesticks"]:
        ts = candle["end_period_ts"]
        if ts not in (when, when + 60):
            continue
        if ts in closes:
            raise ValueError(f"duplicate close for {ticker} at {ts}")
        sides = tuple((candle.get(k) or {}).get("close") for k in ("yes_bid", "yes_ask"))
        if any(p is not None and not 0 <= Decimal(p) <= 1 for p in sides):
            raise ValueError(f"invalid close for {ticker} at {ts}")
        closes[ts] = sides
    # Keep literal 0/1 book boundaries separate from null or absent quotes.
    # A missing decision candle must never be replaced with the next minute.
    return closes.get(when, (None, None)) + closes.get(when + 60, (None, None))


def contracts(archive, series, keys):
    groups = defaultdict(list)
    params = dict(series_ticker=series, limit=1000)
    for page in range(20):
        data = archive.get(f"{series}-{page}", "/historical/markets", **params)
        for market in data["markets"]:
            key = market["event_ticker"]
            if key in keys:
                groups[key].append(market)
        # A six-bin event may straddle a page boundary. Continue until the last
        # group is covered or the archive has moved before the study window.
        if not data.get("cursor") or all(len(groups[k]) >= 6 for k in keys):
            return groups
        last = data["markets"][-1]["event_ticker"].split("-")[1]
        if datetime.strptime(last, "%y%b%d").date() < min(DAYS):
            return groups
        params["cursor"] = data["cursor"]
    raise ValueError(f"pagination failed to reach {series} target dates")


def outcomes(archive, series):
    station = SITES[series][0]
    info = archive.get(series, f"/series/{series}")["series"]
    fees = archive.get(
        series + "-fees", "/series/fee_changes", series_ticker=series, show_historical="true"
    )
    rate = taker_rate(series, info, fees["series_fee_change_arr"])
    keys = {event_id(series, day): day for day in DAYS}
    data = archive.get(series + "-events", "/events", tickers=",".join(keys), limit=200)
    events = {e["event_ticker"]: e for e in data["events"]}
    obs = archive.get(station + "-cli", IEM, station=station, year=2026)["results"]
    by_day = {row["valid"]: row for row in obs}
    if data.get("cursor") or len(events) != len(data["events"]) or len(by_day) != len(obs):
        raise ValueError(f"ambiguous event or CLI index for {series}")
    groups = contracts(archive, series, keys)
    for key, day in keys.items():
        try:
            rows = verify(series, day, events[key], groups[key], by_day[str(day)])
        except (KeyError, ValueError) as exc:
            print(f"Excluded {key}: {exc}", file=sys.stderr)
            continue
        for row in rows:
            yield dict(row, rate=rate)


def run(cache, output, offline=False):
    with requests.Session() as session:
        archive = Archive(cache, session, offline)
        rows = [row for series in SITES for row in outcomes(archive, series)]
        if not rows:
            raise ValueError("no verified events")
        # Prioritize the July holdout during collection. Export in calendar order.
        rows.sort(key=lambda row: (row["day"], row["series"]))
        for row in reversed(rows):
            ticker, ts = row["ticker"], row["decision"]
            payload = archive.get(
                "candles/" + ticker, f"/historical/markets/{ticker}/candlesticks",
                start_ts=ts, end_ts=ts + 60, period_interval=1,
            )
            row.update(zip(PRICES, quotes(ticker, ts, payload), strict=True))

    with output.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows) // 6, "verified events,", len(rows), "markets")
    for k in PRICES:
        values = [Decimal(r[k]) for r in rows if r[k] is not None]
        print(k, len(rows) - len(values), "missing,", sum(v in (0, 1) for v in values), "boundaries")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--offline", action="store_true", help="Require a complete local snapshot")
    run(**vars(parser.parse_args()))
