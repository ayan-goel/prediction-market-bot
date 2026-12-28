"""Cache the free 2026 MLB schedule and public Kalshi game-winner archives."""

import argparse
import json
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

MLB = "https://statsapi.mlb.com/api/v1"
KALSHI = "https://api.elections.kalshi.com/trade-api/v2"
SERIES = "KXMLBGAME"
EASTERN = ZoneInfo("America/New_York")


def get_json(session, root, name, url, **params):
    path = root / (name + ".json")
    if session is None or path.exists():
        return json.loads(path.read_bytes())
    path.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(7):
        # Keep one request in flight and back off on throttling. A failed request
        # must never silently turn into an absent quote or an excluded game.
        time.sleep(0.13 if not attempt else 2 ** (attempt - 1))
        try:
            response = session.get(url, params=params, timeout=30)
            response.raise_for_status()
            data = response.json()
        except requests.RequestException as error:
            if attempt == 6 or (error.response is not None
                                and error.response.status_code < 500
                                and error.response.status_code != 429):
                raise
            continue
        temp = path.with_suffix(".partial")
        temp.write_bytes(response.content)
        temp.replace(path)
        return data


def timestamp(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError("ambiguous timestamp")
    return dt.timestamp()


def event_key(game, teams):
    local = datetime.fromtimestamp(timestamp(game["gameDate"]), EASTERN)
    pair = "".join(teams[game["teams"][side]["team"]["id"]] for side in ("away", "home"))
    return f"{SERIES}-{local:%y%b%d%H%M}{pair}".upper()


def download(root, session=None):
    def get(name, path, **params):
        return get_json(session, root, name, KALSHI + path, **params)

    teams = get_json(session, root, "teams", MLB + "/teams", sportId=1, season=2026)
    teams = {t["id"]: t["abbreviation"] for t in teams["teams"]}
    schedule = get_json(session, root, "schedule", MLB + "/schedule",
                        sportId=1, season=2026, gameType="R", hydrate="gameInfo")
    games = [g for d in schedule["dates"] for g in d["games"]
             if g["gameType"] == "R" and g["status"]["codedGameState"] == "F"]
    fees = get("fees", "/series/fee_changes", series_ticker=SERIES, show_historical="true")
    markets = {}
    params = dict(series_ticker=SERIES, limit=1000)
    for page in range(30):
        data = get(f"markets-{page}", "/historical/markets", **params)
        for m in data["markets"]:
            if m["ticker"] in markets:
                raise ValueError("duplicate market page entry")
            markets[m["ticker"]] = m
        if not data["cursor"]:
            break
        params["cursor"] = data["cursor"]
    else:
        raise ValueError("incomplete market pagination")

    candidates = {}
    for g in games:
        key = event_key(g, teams)
        home = teams[g["teams"]["home"]["team"]["id"]]
        ticker = f"{key}-{home}"
        if ticker in markets:
            candidates[key] = (ticker, int(timestamp(g["gameDate"])) - 1800)
    keys = sorted(candidates)
    events = {}
    for i in range(0, len(keys), 80):
        batch = keys[i:i + 80]
        data = get(f"events-{i}", "/events", tickers=",".join(batch), limit=200)
        if data["cursor"] or sorted(e["event_ticker"] for e in data["events"]) != batch:
            raise ValueError(f"incomplete event batch {i}")
        events.update((e["event_ticker"], e) for e in data["events"])

    candles = {}
    for ticker, ts in candidates.values():
        candles[ticker] = get(
            f"candles/{ticker}", f"/historical/markets/{ticker}/candlesticks",
            start_ts=ts, end_ts=ts + 60, period_interval=1,
        )
    return games, teams, markets, events, fees["series_fee_change_arr"], candles


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    args = parser.parse_args()
    with requests.Session() as client:
        result = download(args.cache, client)
    print(len(result[0]), "finals,", len(result[-1]), "matched home tickers")
