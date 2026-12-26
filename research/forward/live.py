"""Forward-only Kalshi forecasts. Public GETs only, no exchange credentials."""

import argparse
from datetime import datetime, time as wall_time, timedelta
from decimal import Decimal, ROUND_CEILING
from email.utils import parsedate_to_datetime
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
from statistics import NormalDist
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

API = "https://external-api.kalshi.com/trade-api/v2"
MODEL = "nws-hourly-high-v1"
# NWS grid cells returned by /points at the stations in weather/forecasts.py.
SITES = {
    "KXHIGHCHI": ("Chicago (CLIMDW)", "Chicago", "LOT/72,69"),
    "KXHIGHNY": ("New York City (CLINYC)", "New_York", "OKX/34,45"),
    "KXHIGHPHIL": ("Philadelphia (CLIPHL)", "New_York", "PHI/48,75"),
    "KXHIGHMIA": ("Miami (CLIMIA)", "New_York", "MFL/106,51"),
    "KXHIGHAUS": ("Austin (CLIAUS)", "Chicago", "EWX/159,88"),
    "KXHIGHDEN": ("Denver (CLIDEN)", "Denver", "BOU/74,66"),
    "KXHIGHLAX": ("Los Angeles (CLILAX)", "Los_Angeles", "LOX/148,41"),
}


def encode(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)


class Journal:
    """One locked writer. Never truncate, repair, or replace a prediction on restart."""

    def __init__(self, path):
        self.path = path

    def __enter__(self):
        self.file = self.path.open("a+", encoding="utf-8")
        try:
            fcntl.flock(self.file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.file.seek(0)
            self.rows = []
            self.tip = "0" * 64
            for line in self.file:
                row = json.loads(line)
                if (not line.endswith("\n") or row["previous"] != self.tip
                        or line != encode(row) + "\n"):
                    raise ValueError("invalid or interrupted journal")
                self.tip = hashlib.sha256(line.encode()).hexdigest()
                self.rows.append(row)
        except BaseException:
            self.file.close()
            raise
        return self

    def append(self, kind, payload):
        row = dict(kind=kind, recorded=time.time(), previous=self.tip, data=payload)
        line = encode(row) + "\n"
        self.file.write(line)
        self.file.flush()
        # The immutable decision must reach disk before the delayed quote is requested.
        os.fsync(self.file.fileno())
        self.tip = hashlib.sha256(line.encode()).hexdigest()
        self.rows.append(row)
        return row

    def __exit__(self, *_):
        self.file.close()


def stamp(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError("timezone required")
    return dt.timestamp()


def high(data, day, zone, now):
    props = data["properties"]
    issued = stamp(props["updateTime"])
    if not 0 <= now - issued <= 12 * 3600:
        raise ValueError("stale or future NWS forecast")
    local = ZoneInfo("America/" + zone)
    start = int(datetime.combine(day, wall_time(), local).timestamp())
    end = int(datetime.combine(day + timedelta(days=1), wall_time(), local).timestamp())
    # Local days can have 23 or 25 hours. A partial day can bias the maximum.
    temps = {}
    for r in props["periods"]:
        t = stamp(r["startTime"])
        if start <= t < end:
            if t in temps or r["temperatureUnit"] != "F" or not math.isfinite(r["temperature"]):
                raise ValueError("invalid NWS temperature")
            temps[t] = r["temperature"]
    if set(temps) != set(range(start, end, 3600)):
        raise ValueError("incomplete forecast day")
    return max(temps.values()), issued


def predict(m, key, day, station, center, now):
    if not (m["event_ticker"] == key and m["market_type"] == "binary"
            and m["status"] == "active" and m["result"] == ""
            and stamp(m["open_time"]) <= now < stamp(m["close_time"]) - 3600
            and 0 <= float(m["volume_24h_fp"]) <= 1000):
        return None
    # A deliberately fixed, uncalibrated 3 F uncertainty. Integrate over
    # integer settlement bins using half-degree boundaries.
    dist = NormalDist(center, 3)
    a, b = m.get("floor_strike"), m.get("cap_strike")
    if m["strike_type"] == "greater" and isinstance(a, int) and b is None:
        suffix, rule, p = f"T{a}", f"greater than {a}", 1 - dist.cdf(a + .5)
    elif m["strike_type"] == "less" and isinstance(b, int) and a is None:
        suffix, rule, p = f"T{b}", f"less than {b}", dist.cdf(b - .5)
    elif m["strike_type"] == "between" and isinstance(a, int) and b == a + 1:
        suffix, rule = f"B{a}.5", f"between {a}-{b}"
        p = dist.cdf(b + .5) - dist.cdf(a - .5)
    else:
        return None
    expected = (f"If the maximum temperature recorded at {station} for {day:%b} {day.day}, "
                f"{day.year}, is {rule}° fahrenheit according to The Weather Company, "
                "then the market resolves to Yes.")
    if m["ticker"] == f"{key}-{suffix}" and m["rules_primary"] == expected:
        return p


def book(raw):
    yes, no = raw["yes_dollars"], raw["no_dollars"]
    if not yes or not no:
        return None
    bid, size = map(Decimal, yes[-1])
    other, depth = map(Decimal, no[-1])
    ask = 1 - other
    if not (0 < bid < ask < 1 and size > 0 and depth > 0 and size.is_finite() and depth.is_finite()):
        return None
    return dict(bid=float(bid), ask=float(ask), bid_size=float(size), ask_size=float(depth))
