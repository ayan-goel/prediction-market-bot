"""Collect a separate, append-only reference tape using free public GET endpoints."""

import argparse
import json
import math
from collections import Counter
from datetime import datetime, date, timedelta
from pathlib import Path
from statistics import stdev
import time

import requests

from fair import NY, barrier, cleveland, fed, nyc, sports, threshold

BOOKS = "15,30,75,68,69,79,123,71,76,83,347,1863"
CHART = "https://query1.finance.yahoo.com/v8/finance/chart/"
CPI = "https://www.clevelandfed.org/indicators-and-data/inflation-nowcasting"
EFFR = "https://markets.newyorkfed.org/api/rates/unsecured/effr/last/5.json"
NWS = "https://api.weather.gov/gridpoints/OKX/34,45/forecast/hourly"


def future(data, symbol, now):
    meta = data["chart"]["result"][0]["meta"]
    at = meta["regularMarketTime"]
    # Delayed exchange prints are usable for research only within the declared age bound.
    if meta["symbol"] != symbol or not 0 <= now - at < 3600:
        raise ValueError("stale or mismatched futures price")
    return meta["regularMarketPrice"], at


def cpi(center, cut, sigma):
    # The BLS release rounds monthly inflation to one decimal before settlement.
    return threshold(center, sigma, cut + 0.05)


def snapshot(prices, source, received, universe):
    for key, (prob, end, n) in prices.items():
        if (
            key in universe
            and end > received
            and math.isfinite(prob)
            and 0 <= prob <= 1
        ):
            yield f"{int(received * 1e6)}\t{int(end * 1e6)}\t{key}\t{prob:.8f}\t{source}\t{n}\n"


def get(url):
    result = requests.get(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; research; https://github.com/ayan-goel/prediction-market-bot)"
        },
        timeout=15,
    )
    result.raise_for_status()
    return result


def calendar_sources(labels, universe, tick, slate, days=1):
    # These mappings are deliberately dated. Rolling into the next release or delivery
    # month without checking settlement rules would compare different underlyings.
    now = time.time()
    expiry = now + 420
    for offset in range(days):
        day = slate + timedelta(days=offset)
        for league in ("nba", "nhl", "ncaab", "ncaaf", "nfl"):

            def sport(league=league, day=day):
                url = f"https://api.actionnetwork.com/web/v2/scoreboard/{league}?periods=event&date={day:%Y%m%d}&bookIds={BOOKS}"
                # Some scoreboards return a whole week. Keep a unique date per game so
                # a later response cannot refresh an old quote under the wrong slate.
                games = [
                    g
                    for g in get(url).json()["games"]
                    if datetime.fromisoformat(g["start_time"]).astimezone(NY).date()
                    == day
                ]
                quotes = sports(league, games, labels, now)
                return {
                    key: (p, min(start, expiry), n)
                    for key, (p, start, n) in quotes.items()
                }

            yield (f"{league}_{day:%Y%m%d}" if days > 1 else league), sport

    if slate != date(2026, 12, 18):
        return

    def contract(symbol):
        raw = get(CHART + symbol + "?range=1mo&interval=1d").json()
        p, at = future(raw, symbol, time.time())
        return (
            p,
            min(at + 3600, expiry),
            raw["chart"]["result"][0]["indicators"]["quote"][0]["close"],
        )

    def funds():
        row = get(EFFR).json()["refRates"][0]
        if (
            row["type"] != "EFFR"
            or abs(
                (
                    datetime.now(NY).date()
                    - datetime.fromisoformat(row["effectiveDate"]).date()
                ).days
            )
            > 5
        ):
            raise ValueError("stale EFFR")
        p, end, _ = contract("ZQG27.CBT")
        hike = fed(row["percentRate"], p)
        if hike is None:
            return {}
        return {
            "K:KXFEDDECISION-27JAN-H25": (hike, end, 1),
            "K:KXFEDDECISION-27JAN-H0": (1 - hike, end, 1),
        }

    yield "fed", funds

    def crude():
        p, end, closes = contract("CLG27.NYM")
        # Monday's WTI settlement uses the February contract. Use the dispersion of
        # completed daily log returns, excluding the current partial session.
        history = [v for v in closes[:-1] if v and v > 0]
        if len(history) < 12:
            raise ValueError("insufficient settlement history")
        sigma = stdev(math.log(b / a) for a, b in zip(history, history[1:]))
        return {
            k: (
                threshold(math.log(p) - sigma * sigma / 2, sigma, math.log(barrier(k))),
                end,
                1,
            )
            for k in universe
            if k.startswith("K:KXWTI-26DEC2118-T")
        }

    yield "wti", crude

    def yield10():
        p, end, _ = contract("10YZ26.CBT")
        # December yield futures settle later and use a different benchmark from Pyth.
        # An assumed 8 bp daily change over two sessions is a sensitivity model only.
        return {
            k: (threshold(p, 0.08 * math.sqrt(2), barrier(k) / 100), end, 1)
            for k in universe
            if k.startswith("K:KX10YRRATEEVENT-22DEC260845-T")
        }

    yield "yield_proxy", yield10

    if tick % 6 == 0:

        def inflation():
            html = (
                get(CPI)
                .text.split("Inflation, month-over-month percent change", 1)[1]
                .split("</table>", 1)[0]
            )
            p = cleveland(html, "December 2026")
            return {
                k: (cpi(p, barrier(k), 0.15), now + 2400, 1)
                for k in universe
                if k.startswith("K:KXCPI-26DEC-T")
            }

        yield "cpi_nowcast", inflation

        def weather():
            props = get(NWS).json()["properties"]
            until = min(
                now + 2400,
                datetime.fromisoformat(props["updateTime"]).timestamp() + 12 * 3600,
            )
            temps = {
                r["startTime"]: r["temperature"]
                for r in props["periods"]
                if r["temperatureUnit"] == "F"
                and r["startTime"].startswith("2026-12-19T")
            }
            if len(temps) != 24:
                raise ValueError("incomplete local forecast day")
            return {
                "K:KXHIGHNY-26DEC19-" + k: (p, until, 1)
                for k, p in nyc(max(temps.values())).items()
            }

        yield "nyc_nws", weather


def collect(manifest, output, until, days=1):
    labels = {}
    with manifest.open() as stream:
        for line in stream:
            row = json.loads(line)
            if row["main"]:
                labels[row["label"]] = row["id"]
    universe = set(labels.values())
    slate = datetime.now(NY).date()
    counts = Counter()
    tick = 0
    with output.open("x") as tape:
        while True:
            begin = time.time()
            for source, load in calendar_sources(labels, universe, tick, slate, days):
                try:
                    prices = load()
                    # Align to local receipt, never to a source's earlier observation time.
                    rows = list(snapshot(prices, source, time.time(), universe))
                    tape.writelines(rows)
                    tape.flush()
                    counts[source] += len(rows)
                except (
                    ValueError,
                    KeyError,
                    IndexError,
                    TypeError,
                    requests.RequestException,
                ) as e:
                    print(source, "unavailable", type(e).__name__, flush=True)
            tick += 1
            if tick % 12 == 1:
                print(tick, dict(counts), flush=True)
            if begin + 300 >= until:
                break
            time.sleep(max(0, begin + 300 - time.time()))
    print("collected", tick, dict(counts))


if __name__ == "__main__":
    from forward.deadline import arm
    arm()
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--until", type=int, default=0, help="Unix seconds, default one capture"
    )
    parser.add_argument("--days", type=int, choices=[1, 2, 3], default=1)
    collect(**vars(parser.parse_args()))
