"""Collect game-day reports and historical prices. Public reads only."""

from datetime import date, datetime, time, timedelta
import json
from pathlib import Path
import sys
from time import sleep
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
BASE = "https://external-api.kalshi.com/trade-api/v2"
HOOP = "https://raw.githubusercontent.com/sportsdataverse/hoopR-nba-data/main/nba"
NBA = "https://ak-static.cms.nba.com/referee/injury/Injury-Report_"
TERMS = {"NY":"NYK","GS":"GSW","UTAH":"UTA","SA":"SAS","NO":"NOP","WSH":"WAS"}


def tip(value):
    return datetime.fromisoformat(value).astimezone(NY)


def ticker(day,away,home):
    h = TERMS.get(home,home)
    return f"KXNBAGAME-{day:%y%b%d}{TERMS.get(away,away)}{h}-{h}".upper()


def cache(session,path,url,optional=False,**params):
    if path.exists():
        return path.read_bytes()
    path.parent.mkdir(exist_ok=True,parents=True)
    for attempt in range(4):
        sleep(.14 if not attempt else 2**attempt)
        try:
            r = session.get(url,params=params,timeout=20)
            if optional and r.status_code in (403,404):
                return None
            r.raise_for_status()
            if path.suffix == ".json":
                r.json()
            if path.suffix == ".pdf" and not r.content.startswith(b"%PDF-"):
                return None
            path.write_bytes(r.content)
            return r.content
        except OSError:
            if attempt == 3:
                raise


def collect(root):
    import duckdb
    import requests
    session = requests.Session()
    for season in range(2023,2028):
        name = f"player_box_{season}.parquet"
        cache(session,root/name,HOOP+"/player_box/parquet/"+name)
    cache(session,root/"close.parquet",HOOP+"/betting_lines/closing_lines_odds_api.parquet")
    rows = duckdb.sql(f"""select distinct game_id,game_date_time,team_abbreviation,
        opponent_team_abbreviation from read_parquet('{root}/player_box_*.parquet', union_by_name=true)
        where season_type=2 and home_away='home' order by game_date_time""").fetchall()
    slates = {}
    for game_id,start,home,away in rows:
        dt = start.astimezone(NY)
        d = dt.date()
        if dt.hour < 19 or dt.month not in (11,12,1,2,3,4) or d>date(2026,12,27):
            continue
        if dt.month==4 and dt.day>12:
            continue
        slates.setdefault(d,[]).append((game_id,dt,ticker(d,away,home)))
    markets = {}
    cursor = ""
    for i in range(8):
        raw = cache(session,root/f"markets-{i}.json",BASE+"/historical/markets",
                    series_ticker="KXNBAGAME",cursor=cursor,limit=1000)
        page = json.loads(raw)
        markets.update((m["ticker"],m) for m in page["markets"])
        cursor = page["cursor"]
        if not cursor:
            break
    # Known schedule and team ids determine the sample before any scoring.
    for day,slate in sorted(slates.items(),reverse=True):
        if day < date(2023,11,1):
            continue
        name = root/"injuries"/f"{day}.pdf"
        # Earlier files labeled 05PM may actually carry 17:30 bulletins.
        # The parser separately checks the embedded timestamp and issue line.
        for suffix in (["05_00PM","05PM"] if day>=date(2026,1,1) else ["05PM","05_00PM"]):
            if cache(session,name,f"{NBA}{day}_{suffix}.pdf",True):
                break
        if not name.exists():
            continue
        for game_id,dt,key in slate:
            if day < date(2025,11,1):
                continue
            m = markets.get(key)
            live = day >= date(2026,11,18)
            if not m and live:
                raw = cache(session,root/"recent"/f"{key}.json",BASE+f"/markets/{key}",True)
                m = json.loads(raw)["market"] if raw else None
            if not m or m["status"]!="finalized":
                continue
            start=int(datetime.combine(day,time(16),NY).timestamp())
            end=int(dt.timestamp())-60
            path = ("/series/KXNBAGAME" if live else "/historical")+f"/markets/{key}/candlesticks"
            cache(session,root/"bars"/f"{key}.json",BASE+path,True,
                  start_ts=start-600,end_ts=end,period_interval=1)
            if day>=date(2026,3,1):
                url = f"https://sports.core.api.espn.com/v2/sports/basketball/leagues/nba/events/{game_id}/competitions/{game_id}/odds"
                cache(session,root/"odds"/f"{game_id}.json",url,True)
    print({k:len(list((root/k).glob("*"))) for k in ("injuries","bars","odds")})


if __name__ == "__main__":
    collect(Path(sys.argv[1]))
