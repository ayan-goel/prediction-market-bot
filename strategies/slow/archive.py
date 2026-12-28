"""Public EPL tape, with Betfair closing prices reserved for evaluation."""

import csv
from datetime import datetime
import json
from pathlib import Path
import sys
import time
from zoneinfo import ZoneInfo

import requests

API = "https://external-api.kalshi.com/trade-api/v2"
TEAMS = dict(zip(
    "Arsenal|Aston Villa|Bournemouth|Brentford|Brighton|Chelsea|Coventry|Crystal Palace|Everton|Fulham|Hull|Ipswich|Leeds|Liverpool|Man City|Man United|Newcastle|Nott'm Forest|Sunderland|Tottenham".split("|"),
    "ARS AVL BOU BRE BRI CFC COV CRY EVE FUL HUL IPS LEE LFC MCI MUN NEW NFO SUN TOT".split(), strict=True))


def fixtures(rows):
    for row in rows:
        dt = datetime.strptime(row["Date"]+" "+row["Time"], "%d/%m/%Y %H:%M").replace(
            tzinfo=ZoneInfo("Europe/London"))
        if not "2026-11-21" <= str(dt.date()) <= "2026-12-27":
            continue
        home, away = TEAMS[row["HomeTeam"]], TEAMS[row["AwayTeam"]]
        key = f"KXEPLGAME-{dt:%y%b%d}{home}{away}".upper()
        odds = [row["BFEC"+k] for k in "HDA"]
        weights = [1/float(v) for v in odds] if all(odds) else []
        yield dict(key=key, start=int(dt.timestamp()), result="HDA".index(row["FTR"]),
                   benchmark=[v/sum(weights) for v in weights],
                   tickers=[key+"-"+s for s in (home,"TIE",away)])


def download(root, college=None, extended=False):
    root.mkdir(exist_ok=True, parents=True)
    http = requests.Session()

    def fetch(name, url, **params):
        path = root / (name+".json")
        if path.exists():
            return json.loads(path.read_bytes())
        for n in range(6):
            time.sleep(.18 if not n else 2**n)
            try:
                resp = http.get(API+url, params=params, timeout=20)
                resp.raise_for_status()
                data = resp.json()
            except requests.RequestException:
                if n == 5:
                    raise
                continue
            path.write_bytes(resp.content)
            return data

    series = "KXNCAAMBGAME" if college else "KXEPLGAME"
    if college:
        games = []
        for g in json.loads(Path(college).read_bytes()):
            if g.get("close") is None:
                continue
            games.append(dict(key=g["key"], start=g["start"], result=int(g["margin"]<0),
                              tickers=[g["ticker"]], benchmark=[g["close"]], model=g["model"]))
    else:
        csv_file = root/"E0.csv"
        if not csv_file.exists():
            resp = http.get("https://www.football-data.co.uk/mmz4281/2627/E0.csv", timeout=20)
            resp.raise_for_status()
            csv_file.write_bytes(resp.content)
        with csv_file.open(encoding="utf-8-sig") as f:
            games = list(fixtures(csv.DictReader(f)))
    fetch("fees","/series/fee_changes",series_ticker=series,show_historical="true")
    fetch("series",f"/series/{series}")
    fetch("programs","/incentive_programs",series_ticker=series,type="liquidity",limit=10000)
    present = set()
    for i in range(0,len(games),50):
        batch = fetch("events"+str(i),"/events",tickers=",".join(g["key"] for g in games[i:i+50]),
              with_nested_markets="true",limit=100)
        present.update(m["ticker"] for e in batch["events"] for m in e["markets"])
    games = [g for g in games if set(g["tickers"]) <= present]
    (root/"games.json").write_text(json.dumps(games))
    for g in games:
        t, key = g["start"]-(86400 if college else 21600), g["key"]
        fetch(key,f"/series/{series}/events/{key}/candlesticks",
              start_ts=t-600,end_ts=t+3960 if college and not extended else g["start"]-60,period_interval=1)
        if college and not extended:
            fetch(key+"-close",f"/series/{series}/events/{key}/candlesticks",
                  start_ts=g["start"]-420,end_ts=g["start"]-60,period_interval=1)
        for ticker in g["tickers"]:
            # Pad API boundaries and filter by the print's fractional timestamp on replay.
            cursor = ""
            for page in range(20):
                data = fetch(f"{ticker}-{page}","/markets/trades",ticker=ticker,limit=1000,
                             min_ts=t-3601,max_ts=(g["start"]-3500 if extended else t+3601),cursor=cursor)
                cursor = data.get("cursor")
                if not cursor:
                    break
            else:
                raise ValueError("trades truncated")
    print(len(games), "fixtures cached")


if __name__ == "__main__":
    download(Path(sys.argv[1]), *sys.argv[2:])
