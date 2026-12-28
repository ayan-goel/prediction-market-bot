"""Public settled forecasts and indicative five-contract scenarios, December 2026."""

import argparse
import csv
import gzip
import hashlib
import json
import re
import threading
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

K = "https://external-api.kalshi.com/trade-api/v2"
GAMMA = "https://gamma-api.polymarket.com/events"
PRICES = "https://data-api.polymarket.com/v2/prices-history"
HOUR = 3600
START, SPLIT, END = (int(datetime(2026, 12, d, tzinfo=timezone.utc).timestamp())
                     for d in (1, 13, 18))
# The sample covers standard time only. Daily highs stop at 23:59 local time.
HIGH = {"KXHIGHNY": 5, "KXHIGHMIA": 5, "KXHIGHPHIL": 5, "KXHIGHCHI": 6,
        "KXHIGHAUS": 6, "KXHIGHDEN": 7, "KXHIGHLAX": 8}
QUARTER = ("KXBTC15M", "KXETH15M")
INDEX = ("KXINX", "KXNASDAQ100")
POLY = {"bitcoin-above": 17, "ethereum-above": 17,
        "highest-temperature-in-nyc": 12, "highest-temperature-in-london": 12}


def stamp(iso):
    return datetime.fromisoformat(iso).timestamp()


def schedule(event):
    # Only pre-specified expiries from the contract identifier can set the clock.
    # Backing up from a realized early close could sample precisely before news.
    series, tail = event.split("-", 1)
    if series in QUARTER and re.fullmatch(r"26(?:NOV|DEC)\d{6}", tail):
        fmt, offset = "%y%b%d%H%M", 5 * HOUR
    elif series in INDEX and re.fullmatch(r"26DEC\d{2}H1600", tail):
        fmt, offset = "%y%b%dH1600", 21 * HOUR
    elif series in HIGH and re.fullmatch(r"26(?:NOV|DEC)\d{2}", tail):
        fmt, offset = "%y%b%d", (24 + HIGH[series]) * HOUR - 60
    else:
        return None
    return int(datetime.strptime(tail, fmt).replace(tzinfo=timezone.utc).timestamp()) + offset


def partition(at, settled):
    for name, start, end in (("train", START, SPLIT), ("holdout", SPLIT, END)):
        if start <= at < settled < end:
            return name


def touch(bar):
    # Integer ten-thousandths keep trigger boundaries and cash rounding exact.
    bid = Decimal(bar.get("yes_bid", {}).get("close_dollars") or 0)
    ask = Decimal(bar.get("yes_ask", {}).get("close_dollars") or 1)
    if 0 < bid < ask < 1:
        return int(bid * 10000), int(ask * 10000)


def poly_yes(m):
    status = m.get("resolutionStatus") or m.get("umaResolutionStatus")
    if not m.get("closed") or status != "resolved":
        return
    outcomes, prices, tokens = (json.loads(m.get(k) or "[]")
                                for k in ("outcomes", "outcomePrices", "clobTokenIds"))
    if (sorted(outcomes) == ["No", "Yes"] and sorted(map(float, prices)) == [0, 1]
            and len(tokens) == len(set(tokens)) == 2):
        i = outcomes.index("Yes")
        return tokens[i], int(float(prices[i]))


class Archive:
    def __init__(self, cache):
        self.cache = cache
        self.local = threading.local()
        cache.mkdir(parents=True, exist_ok=True)

    def get(self, url, **params):
        # Cache the public GET payloads so the same study can be replayed offline.
        request = requests.Request("GET", url, params=params).prepare()
        path = self.cache / (hashlib.sha256(request.url.encode()).hexdigest() + ".gz")
        if path.exists():
            with gzip.open(path) as f:
                return json.load(f)
        if not hasattr(self.local, "session"):
            session = self.local.session = requests.Session()
            retry = Retry(total=4, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
            session.mount("https://", HTTPAdapter(max_retries=retry))
        r = self.local.session.send(request, timeout=25, allow_redirects=False)
        r.raise_for_status()
        value = r.json()
        path.write_bytes(gzip.compress(r.content, compresslevel=2))
        return value


@dataclass(frozen=True)
class Market:
    venue: str
    category: str
    event: str
    instrument: str
    opened: float
    expiry: int
    settled: float
    yes: int


@dataclass(frozen=True)
class Point:
    market: Market
    at: int
    forecast: float
    bid: int = 0
    ask: int = 0

    @property
    def minutes(self):
        return (self.market.expiry - self.at) // 60

    @property
    def split(self):
        return partition(self.at, self.market.settled)


def valid_close(series, expiry, close, rule):
    # Some early December daily highs carry an administrative close 61 minutes
    # later. Keep the earlier fixed rule time even for those contracts.
    return close == expiry or (series in HIGH and close == expiry + 3660
                               and "11:59 PM local time" in rule)


def kalshi_series(api, series):
    counts, markets = Counter(), {}
    metadata = api.get(f"{K}/series/{series}")["series"]
    # The fixed taker model below applies only to standard single contracts.
    if (metadata["fee_type"], metadata["fee_multiplier"]) != ("quadratic", 1):
        raise ValueError(f"Recheck fees for {series}")
    cursor = ""
    while True:
        page = api.get(f"{K}/markets", status="settled", series_ticker=series,
                       limit=1000, min_close_ts=START, max_close_ts=END, cursor=cursor)
        for m in page["markets"]:
            ticker, event = m["ticker"], m["event_ticker"]
            expiry = schedule(event)
            yes = {"yes": 1, "no": 0}.get(m["result"])
            if (not expiry or not START <= expiry < END
                    or not valid_close(series, expiry, stamp(m["close_time"]),
                                       m.get("early_close_condition", ""))):
                counts["off_schedule"] += 1
            elif (m["status"] != "finalized" or yes is None or not m.get("settlement_ts")
                  or float(m["settlement_value_dollars"]) != yes
                  or float(m["notional_value_dollars"]) != 1):
                counts["nonbinary_or_unverified"] += 1
            elif ticker in markets:
                counts["duplicate"] += 1
            else:
                category = "crypto" if series in QUARTER else "index" if series in INDEX else "weather"
                markets[ticker] = Market("Kalshi", category, event, ticker, stamp(m["open_time"]),
                                         expiry, stamp(m["settlement_ts"]), yes)
        cursor = page.get("cursor")
        if not cursor:
            break
    counts["verified"] = len(markets)
    return series, counts, list(markets.values())


def poly_event(api, series, day):
    counts, markets = Counter(), []
    slug = f"{series}-on-december-{day}-2026"
    expiry = START + ((day - 1) * 24 + POLY[series]) * HOUR
    events = api.get(GAMMA, slug=slug)
    if not events:
        counts["missing_event"] += 1
    for event in events:
        assert event["slug"] == slug
        for m in event["markets"]:
            resolved = poly_yes(m)
            if not resolved or not m.get("closedTime"):
                counts["nonbinary_or_unverified"] += 1
            elif stamp(m["endDate"]) != expiry or stamp(m["closedTime"]) < expiry:
                counts["off_schedule"] += 1
            else:
                token, yes = resolved
                category = "crypto" if POLY[series] == 17 else "weather"
                markets.append(Market("Polymarket", category, slug, token, stamp(m["startDate"]),
                                      expiry, stamp(m["closedTime"]), yes))
    counts["verified"] = len(markets)
    return series, counts, markets


def samples(m):
    if m.venue == "Kalshi" and m.category == "crypto":
        return [m.expiry - n * 60 for n in (10, 5, 1)]
    # Weather candles end at the top of the hour, 59 minutes before last trade.
    return [m.expiry - n * HOUR + (60 if m.expiry % HOUR else 0) for n in (12, 6, 1)]


def batches(markets):
    # Kalshi caps requests at 100 tickers and 10,000 ticker-periods including
    # times outside a contract's life. Leave room for the boundary periods.
    for step in (1, 60):
        group = []
        for m in sorted(markets, key=lambda m: (m.expiry, m.instrument)):
            if m.venue == "Polymarket":
                if step == 60:
                    yield [m]
                continue
            if (step == 1) != (m.category == "crypto"):
                continue
            if group and (len(group) == 100 or
                          (len(group) + 1) * ((m.expiry - samples(group[0])[0]) // (step * 60) + 3) > 9900):
                yield group
                group = []
            group.append(m)
        if group:
            yield group


def prices(api, group):
    first = group[0]
    if first.venue == "Polymarket":
        # Charge a full hour for bucket availability even if stamped at its end.
        data = api.get(PRICES, tokenId=first.instrument, start=first.expiry - 13 * HOUR,
                       end=first.expiry - HOUR, bucketSeconds=HOUR)
        return {first.instrument: {p["timestamp"] + HOUR: (float(p["price"]), 0, 0)
                                   for p in data["data"] if p["resolution_seconds"] == HOUR
                                   and 0 < float(p["price"]) < 1}}
    step = 1 if first.category == "crypto" else 60
    data = api.get(f"{K}/markets/candlesticks",
                   market_tickers=",".join(m.instrument for m in group),
                   start_ts=samples(first)[0] - step * 60, end_ts=group[-1].expiry,
                   period_interval=step)
    return {m["market_ticker"]: {bar["end_period_ts"]: (sum(pair) / 20000, *pair)
                                 for bar in m["candlesticks"] if (pair := touch(bar))}
            for m in data["markets"]}


def collect(api):
    changes = api.get(f"{K}/series/fee_changes", show_historical="true")["series_fee_change_arr"]
    series = (*QUARTER, *INDEX, *HIGH)
    if any(m["series_ticker"] in series and START <= stamp(m["scheduled_ts"]) < END
           for m in changes):
        raise ValueError("Review fee changes during the sample")
    audit, markets, points = defaultdict(Counter), {}, []
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(kalshi_series, api, s) for s in series]
        jobs += [pool.submit(poly_event, api, s, day) for s in POLY for day in range(1, 18)]
        for job in jobs:
            label, counts, verified = job.result()
            audit[label].update(counts)
            for m in verified:
                if m.instrument in markets:
                    raise ValueError(f"Repeated market {m.instrument}")
                markets[m.instrument] = m
        groups = list(batches(markets.values()))
        for group, history in zip(groups, pool.map(lambda g: prices(api, g), groups)):
            for m in group:
                label = m.event.split("-on-december-")[0] if m.venue == "Polymarket" else m.event.split("-")[0]
                for at in samples(m):
                    observed = at - (HOUR if m.venue == "Polymarket" else 0)
                    if not partition(observed, m.settled) or not partition(at, m.settled):
                        audit[label]["outside_partition"] += 1
                    elif observed < m.opened:
                        audit[label]["before_open"] += 1
                    elif at not in history.get(m.instrument, {}):
                        audit[label]["no_valid_price"] += 1
                    else:
                        points.append(Point(m, at, *history[m.instrument][at]))
                        audit[label]["used"] += 1
    return points, audit


SIDES = ("buy_favorite", "sell_longshot", "fade_favorite")
WINDOWS = ("all", "last_hour", "earlier")
SIZE = 5


def first_points(points):
    # Comparing windows is a set of separate scenarios. A market cannot re-enter
    # the same scenario, even if its forecast later crosses the opposite tail.
    seen = set()
    for p in sorted(points, key=lambda p: (p.at, p.market.instrument)):
        if p.market.instrument not in seen:
            seen.add(p.market.instrument)
            yield p


def select(points, side, threshold, window):
    def eligible(p):
        if p.market.venue != "Kalshi":
            return False
        if window != "all" and (window == "last_hour") != (p.minutes <= 60):
            return False
        if side == "sell_longshot":
            return p.bid + p.ask <= 200 * (100 - threshold)
        return p.bid + p.ask >= 200 * threshold

    return list(first_points(p for p in points if eligible(p)))


def trade(p, side):
    # A YES sale buys fully collateralized NO at the complement of the YES bid.
    # Round up to a microdollar then align the debit to $0.0001. For an exact
    # 4-place principal, the two upward roundings equal one ceiling in these units.
    if p.market.venue != "Kalshi" or not 0 < p.bid < p.ask < 10000:
        raise ValueError("Two-sided Kalshi quotes required")
    buy = side == "buy_favorite"
    price = p.ask if buy else 10000 - p.bid
    fee = (SIZE * 7 * price * (10000 - price) + 999999) // 1000000
    win = int(p.market.yes == buy)
    gross = SIZE * (10000 * win - price)
    capital = (SIZE * price + fee) / 10000
    return dict(instrument=p.market.instrument, event=p.market.event, category=p.market.category,
                entry=p.at, settled=p.market.settled, minutes=p.minutes, forecast=p.forecast,
                yes=p.market.yes, paid=price / 10000, win=win, gross=gross / 10000,
                fee=fee / 10000, net=(gross - fee) / 10000, capital=capital,
                dollar_hours=capital * (p.market.settled - p.at) / HOUR)


def risk(trades):
    events, days, cash, pnl = Counter(), Counter(), Counter(), Counter()
    stress = Counter()
    for t in trades:
        events[t["event"]] += t["net"]
        days[t["entry"] // 86400] += t["net"]
        stress[t["entry"] // 86400] += t["net"] - 0.01 * SIZE
        cash[t["entry"]] += t["capital"]
        cash[t["settled"]] -= t["capital"]
        pnl[t["settled"]] += t["net"]
    deployed = peak = drawdown = high = equity = 0
    # Realized drawdown is measured on settlement, grouping simultaneous outcomes.
    # No interim depth is available to mark or liquidate the open exposure.
    for at in sorted(cash):
        deployed += cash[at]
        peak = max(peak, deployed)
        equity += pnl[at]
        high = max(high, equity)
        drawdown = max(drawdown, high - equity)
    n = len(trades)

    def total(k):
        return sum(t[k] for t in trades)

    net, hours, cost = total("net"), total("dollar_hours"), total("capital")
    return dict(n=n, events=len(events), days=len(days), wins=total("win"),
                hit=total("win") / n if n else None, gross=total("gross"), fees=total("fee"),
                net=net, net_plus_cent_cost=net - 0.01 * SIZE * n,
                net_ex_best_event=net - max(events.values(), default=0),
                net_ex_best_day=net - max(days.values(), default=0),
                stress_ex_best_day=sum(stress.values()) - max(stress.values(), default=0),
                stress_positive_days=sum(v > 0 for v in stress.values()),
                deployed=cost, peak=peak, dollar_hours=hours, realized_drawdown=drawdown,
                roi_pct=100 * net / cost if cost else None,
                annualized_pct=100 * 8760 * net / hours if hours else None)


def decile(p):
    return min(9, int(p.forecast * 10))


def score(points):
    n = len(points)
    error = Counter()
    for p in points:
        error[decile(p)] += p.market.yes - p.forecast
    # Weight bin gaps by their sample size so sparse bins do not dominate ECE.
    return dict(n=n, events=len({p.market.event for p in points}),
                mean_p=sum(p.forecast for p in points) / n,
                yes_rate=sum(p.market.yes for p in points) / n,
                brier=sum((p.market.yes - p.forecast)**2 for p in points) / n,
                ece=sum(abs(v) for v in error.values()) / n)


def calibration(points):
    groups = defaultdict(list)
    for p in points:
        for category in ("all", p.market.category):
            groups[p.market.venue, p.split, category, p.minutes].append(p)
    for p in first_points(points):
        for category in ("all", p.market.category):
            groups[p.market.venue, p.split, category, 0].append(p)
    for (venue, split, category, minutes), group in sorted(groups.items()):
        key = dict(venue=venue, split=split, category=category, minutes=minutes or "first")
        yield dict(**key, bin_start="all", **score(group))
        bins = defaultdict(list)
        for p in group:
            bins[decile(p)].append(p)
        for b, rows in sorted(bins.items()):
            yield dict(**key, bin_start=b / 10, **score(rows))


def scenarios(points):
    ledger, entries = [], []
    for venue in ("Kalshi", "Polymarket"):
        for split in ("train", "holdout"):
            subset = [p for p in points if p.market.venue == venue and p.split == split]
            for side in SIDES:
                for level in (90, 95):
                    for window in WINDOWS:
                        threshold = level if side != "sell_longshot" else 100 - level
                        slug = f"{side}_{threshold}_{window}"
                        key = dict(venue=venue, split=split, variant=slug, side=side,
                                   threshold_pct=threshold, window=window)
                        trades = [trade(p, side) for p in select(subset, side, level, window)]
                        if venue == "Polymarket":
                            ledger.append(dict(**key, **dict.fromkeys(risk([])),
                                               status="no_bid_ask"))
                            continue
                        ledger.append(dict(**key, **risk(trades),
                                           status="indicative" if trades else "no_sample"))
                        entries.extend(dict(variant=slug, split=split, **t) for t in trades)
    return ledger, entries


def write_table(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: round(v, 8) if isinstance(v, float) else v for k, v in row.items()})


def write_points(out, points):
    write_table(out / "observations.tsv", [
        dict(**asdict(p.market), at=p.at, forecast=p.forecast, bid=p.bid or None,
             ask=p.ask or None, split=p.split, minutes=p.minutes) for p in points
    ])


def read_points(out):
    points = []
    with (out / "observations.tsv").open() as f:
        for r in csv.DictReader(f, delimiter="\t"):
            m = Market(r["venue"], r["category"], r["event"], r["instrument"],
                       float(r["opened"]), int(r["expiry"]), float(r["settled"]), int(r["yes"]))
            p = Point(m, int(r["at"]), float(r["forecast"]), int(r["bid"] or 0), int(r["ask"] or 0))
            if p.split != r["split"] or p.at not in samples(m):
                raise ValueError(f"Invalid sample time for {m.instrument}")
            points.append(p)
    return points


def plot(path, rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter

    fig, axes = plt.subplots(1, 2, figsize=(10.4, 5.2), sharey=True)
    fig.subplots_adjust(left=.09, right=.975, top=.80, bottom=.19, wspace=.12)
    fig.suptitle("How often did YES win?", y=.96, weight="bold", fontsize=17)
    for ax, venue in zip(axes, ("Kalshi", "Polymarket")):
        ax.plot([0, 1], [0, 1], "--", color="#969fa7", linewidth=1.2)
        for split, color, marker in (("train", "#00776a", "o"), ("holdout", "#b54a19", "s")):
            data = [r for r in rows if r["split"] == split and r["venue"] == venue
                    and r["category"] == "all" and r["minutes"] == "first"
                    and r["bin_start"] != "all"]
            n = sum(r["n"] for r in data)
            # Avoid interpolating through thin bins. Their rates can be based
            # on as few as one outcome, especially on the daily ladders.
            ax.plot([r["mean_p"] for r in data],
                    [r["yes_rate"] if r["n"] >= 30 else float("nan") for r in data],
                    color=color, marker=marker, markersize=5, linewidth=1.5,
                    label=f"{split.title()}  ·  {n:,}")
            thin = [r for r in data if r["n"] < 30]
            ax.scatter([r["mean_p"] for r in thin], [r["yes_rate"] for r in thin],
                       marker=marker, edgecolors=color, facecolors="none", linewidths=1.4)
        ax.set(xlim=(-.02, 1.02), ylim=(-.02, 1.02), xlabel="Mean YES forecast")
        ax.set_title(venue, weight="bold", pad=10)
        ax.xaxis.set_major_formatter(PercentFormatter(1, 0))
        ax.yaxis.set_major_formatter(PercentFormatter(1, 0))
        ax.grid(alpha=.15)
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(loc="upper left", frameon=False)
    axes[0].set_ylabel("Observed YES rate")
    fig.text(.5, .035, "First forecast per market   ·   10-point bins   ·   Open marks have fewer than 30 markets   ·   Dashed line is perfect calibration",
             ha="center", fontsize=9, color="#45525a")
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--cache", type=Path, help="Collect public data into this cache. Omit to replay observations.")
    args = parser.parse_args()
    out = args.out
    if args.cache:
        out.mkdir(parents=True, exist_ok=True)
        points, audit = collect(Archive(args.cache))
        fields = ["verified", "off_schedule", "nonbinary_or_unverified", "duplicate",
                  "missing_event", "outside_partition", "before_open", "no_valid_price", "used"]
        write_table(out / "coverage.tsv", [
            dict(series=k, **{f: counts[f] for f in fields}) for k, counts in audit.items()
        ])
        write_points(out, points)
    else:
        points = read_points(out)
    rows = list(calibration(points))
    ledger, trades = scenarios(points)
    write_table(out / "calibration.tsv", rows)
    write_table(out / "ledger.tsv", ledger)
    write_table(out / "entries.tsv", trades)
    plot(out / "curve.png", rows)


if __name__ == "__main__":
    main()
