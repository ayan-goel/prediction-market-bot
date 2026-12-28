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
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

if __package__:
    from . import deadline
else:
    import deadline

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
        deadline.check()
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


def choose(quotes, now):
    # Limit exposure to one contract per event. Two displayed units leave
    # one unit of depth as a buffer, and the 3-cent hurdle is after fees.
    best, edge = None, Decimal(".03")
    for q in quotes:
        if not 0 <= now - q["received"] <= 60:
            continue
        p = Decimal(str(q["probability"]))
        for side, prob, price, size in (
            ("yes", p, Decimal(str(q["ask"])), q["ask_size"]),
            ("no", 1-p, 1-Decimal(str(q["bid"])), q["bid_size"]),
        ):
            fee = (Decimal(".07") * price * (1-price)).quantize(Decimal(".0001"), ROUND_CEILING)
            if size >= 2 and prob - price - fee > edge:
                edge = prob - price - fee
                best = dict(ticker=q["ticker"], side=side, price=float(price), fee=float(fee))
    return best


def fill(order, later, delay):
    if not later or not 5 <= delay <= 90:
        return False
    if order["side"] == "yes":
        return later["ask_size"] >= 2 and later["ask"] <= order["price"]
    return later["bid_size"] >= 2 and 1 - Decimal(str(later["bid"])) <= Decimal(str(order["price"]))


def payout(ticker, m, recorded, now):
    outcome = {"yes": 1, "no": 0}.get(m["result"])
    if (m["ticker"] == ticker and m["status"] == "finalized" and outcome is not None
            and Decimal(m["settlement_value_dollars"]) == outcome
            and recorded < stamp(m["settlement_ts"]) <= now):
        return outcome


def get(url, *, live_book=False):
    deadline.check()
    # Public data only. Throttle serial Kalshi calls across discovery, settlement
    # and depth checks so a burst of quiet strikes does not starve later events.
    if url.startswith(API + "/"):
        time.sleep(.22)
    request = Request(url, headers={"User-Agent": "prediction-market-bot/1 (github.com/ayan-goel/prediction-market-bot)",
                                    "Cache-Control": "no-cache"})
    with urlopen(request, timeout=12) as response:
        data = json.load(response)
        now = time.time()
        if live_book and abs(now - parsedate_to_datetime(response.headers["Date"]).timestamp()) > 5:
            raise ValueError("stale order book response")
    return data, now


def depth(ticker):
    data, received = get(f"{API}/markets/{ticker}/orderbook?depth=1", live_book=True)
    current = book(data["orderbook_fp"])
    return dict(current, received=received) if current else None


def forecast(series, day, key, data):
    station, zone, grid = SITES[series]
    e = data["event"]
    if (e["event_ticker"] != key or e["series_ticker"] != series or not e["mutually_exclusive"]
            or e.get("fee_type_override") is not None or e.get("fee_multiplier_override") is not None):
        raise ValueError("unexpected event terms")
    info = get(f"{API}/series/{series}")[0]["series"]
    if info["ticker"] != series or info["fee_type"] != "quadratic" or info["fee_multiplier"] != 1:
        raise ValueError("review taker fee")
    source = f"https://api.weather.gov/gridpoints/{grid}/forecast/hourly"
    raw, received = get(source)
    center, issued = high(raw, day, zone, received)
    quotes = []
    for m in sorted(data["markets"], key=lambda r: r["ticker"]):
        p = predict(m, key, day, station, center, time.time())
        if p is None:
            continue
        q = depth(m["ticker"])
        if q:
            quotes.append(dict(q, ticker=m["ticker"], probability=p, volume=m["volume_24h_fp"],
                               rule=m["rules_primary"], close=stamp(m["close_time"])))
    if not quotes or datetime.now(ZoneInfo("America/" + zone)).date() >= day:
        return None
    return dict(event=key, model=MODEL, source=source, issued=issued, received=received,
                high_f=center, quotes=quotes, order=choose(quotes, time.time()))


def execute(journal, row):
    d, at = row["data"], row["recorded"]
    order = d["order"]
    if not order:
        return
    # Never retry an unfavorable snapshot. A restart outside the original
    # window records a missed opportunity instead of inventing a late fill.
    later = None
    if 0 <= time.time() - at < 90:
        time.sleep(max(0, at + 5.1 - time.time()))
        try:
            later = depth(order["ticker"])
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print("depth unavailable", order["ticker"], type(exc).__name__, flush=True)
    delay = time.time() - at
    journal.append("execution", dict(event=d["event"], later=later,
                                     delay=delay, filled=fill(order, later, delay)))


def score(d, outcomes, filled):
    scores = []
    for q in d["quotes"]:
        y = outcomes[q["ticker"]]
        mid = (q["bid"] + q["ask"]) / 2
        scores.append(dict(ticker=q["ticker"], outcome=y, model_brier=(q["probability"]-y)**2,
                           market_brier=(mid-y)**2))
    net = 0
    if filled:
        order = d["order"]
        won = outcomes[order["ticker"]] == (order["side"] == "yes")
        net = round(int(won) - order["price"] - order["fee"], 4)
    return dict(event=d["event"], scores=scores, filled=filled, net=net)


def settle(journal, row, filled):
    d = row["data"]
    if time.time() <= max(q["close"] for q in d["quotes"]):
        return
    data, received = get(f'{API}/events/{d["event"]}')
    markets = {m["ticker"]: m for m in data["markets"]}
    outcomes = {}
    evidence = {}
    for q in d["quotes"]:
        ticker = q["ticker"]
        m = markets[ticker]
        y = payout(ticker, m, row["recorded"], received)
        if y is None:
            return
        outcomes[ticker] = y
        evidence[ticker] = m["settlement_ts"]
    journal.append("score", dict(score(d, outcomes, filled), settlements=evidence, received=received))


def cycle(journal, all_feeds=False, pause_weak=False, studies=False):
    deadline.check()
    pending = {r["data"]["event"]: r for r in journal.rows if r["kind"] == "forecast"}
    executions = {r["data"]["event"]: r["data"]["filled"] for r in journal.rows
                  if r["kind"] == "execution"}
    done = {r["data"]["event"] for r in journal.rows if r["kind"] == "score"}
    for key, row in pending.items():
        if key in done:
            continue
        if row["data"]["order"] and key not in executions:
            execute(journal, row)
            continue
        try:
            settle(journal, row, executions.get(key, False))
        except (OSError, KeyError, TypeError, ValueError) as exc:
            print("settlement unavailable", key, type(exc).__name__, flush=True)
    def publish(d):
        row = journal.append("forecast", d)
        print(d["event"], len(d["quotes"]), "forecasts", journal.tip, flush=True)
        execute(journal, row)

    for series, (_, zone, _) in (() if pause_weak else SITES.items()):
        local = datetime.now(ZoneInfo("America/" + zone))
        if local.hour < 10:
            continue
        day = local.date() + timedelta(days=1)
        key = f"{series}-{day:%y%b%d}".upper()
        if key in pending:
            continue
        try:
            data, _ = get(f"{API}/events/{key}")
            d = forecast(series, day, key, data)
        except (OSError, KeyError, TypeError, ValueError) as exc:
            print("forecast unavailable", key, str(exc)[:120], flush=True)
            continue
        if d:
            publish(d)
    if all_feeds:
        if __package__:
            from . import feeds
        else:
            import feeds
        feeds.collect(journal, publish, pause_weak)
    if studies:
        from college import watch
        from slow import paper
        from rewards import watch as rewards
        from forward.feeds import ERRORS
        for fn, args in ((paper.run, (journal,)), (watch.run, (journal,publish)), (rewards.run, (journal,))):
            deadline.check()
            try:
                fn(*args)
            except ERRORS as exc:
                print(fn.__module__, "unavailable", type(exc).__name__, str(exc)[:120], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("journal", type=Path)
    parser.add_argument("--loop", action="store_true", help="Check every 30 minutes while awake")
    parser.add_argument("--all-feeds", action="store_true", help="Include non-weather sources")
    parser.add_argument("--pause-weak", action="store_true", help="Settle existing weather and crypto only")
    parser.add_argument("--studies", action="store_true", help="Include passive quotes and college models")
    args = parser.parse_args()
    deadline.arm()
    args.journal.parent.mkdir(parents=True, exist_ok=True)
    # Keep a singleton lock during the half-hour sleep as well as active I/O.
    singleton = args.journal.with_suffix(".lock").open("a")
    try:
        fcntl.flock(singleton, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit(0)
    while True:
        deadline.check()
        with Journal(args.journal) as tape:
            cycle(tape, args.all_feeds, args.pause_weak, args.studies)
            print("journal", len(tape.rows), tape.tip, flush=True)
        if not args.loop:
            break
        time.sleep(1800)
