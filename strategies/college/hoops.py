"""Opponent-adjusted margins for men's college games outside five major conferences."""

from collections import defaultdict
from datetime import date, datetime, timedelta
import json
import math
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

ESPN = "https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball"
CORE = "https://sports.core.api.espn.com/v2/sports/basketball/leagues/mens-college-basketball"
NY = ZoneInfo("America/New_York")


def odds(home, away):
    def implied(x):
        x = int(x)
        if abs(x) < 100:
            raise ValueError("invalid moneyline")
        return 100/(100+x) if x > 0 else x/(x-100)
    h, a = implied(home), implied(away)
    return h/(h+a)


def slate(day):
    return f"{ESPN}/scoreboard?groups=50&limit=500&dates={day:%Y%m%d}"


def games(doc):
    for event in doc["events"]:
        c = event["competitions"][0]
        sides = {s["homeAway"]: s for s in c["competitors"]}
        h, a = sides["home"], sides["away"]
        start = datetime.fromisoformat(event["date"]).astimezone(NY)
        conf = {s["team"].get("conferenceId") for s in (h,a)}
        if None in conf or "0" in conf:
            continue
        status = event["status"]["type"]["name"]
        final = status == "STATUS_FINAL"
        if not final and status != "STATUS_SCHEDULED":
            continue
        home, away = (s["team"]["abbreviation"] for s in (h,a))
        key = f"KXNCAAMBGAME-{start:%y%b%d}{away}{home}".upper()
        yield dict(day=str(start.date()), start=int(start.timestamp()), id=event["id"],
                   home=h["id"], away=a["id"], neutral=c["neutralSite"], key=key,
                   ticker=key+"-"+home, small=not conf & {"2","4","7","8","23"},
                   margin=int(h["score"])-int(a["score"]) if final else None)


def ratings(history, day):
    # Exclude yesterday and today to avoid partial results from overnight games.
    limit = str(date.fromisoformat(day)-timedelta(days=1))
    data = defaultdict(list)
    for g in history:
        if g["day"] >= limit or g["margin"] is None:
            continue
        margin = min(25,max(-25,g["margin"])) - (0 if g["neutral"] else 3)
        h,a = g["home"],g["away"]
        data[h].append((a,margin))
        data[a].append((h,-margin))
    # Cap blowouts and shrink toward league average with four pseudo-games.
    # Simultaneous updates keep strength-of-schedule independent of row order.
    r = {t:0 for t in data}
    for _ in range(8):
        r = {t:sum(r[o]+m for o,m in rows)/(len(rows)+4) for t,rows in data.items()}
    return {t:v for t,v in r.items() if len(data[t]) >= 5}


def probability(r, g):
    if not g["small"] or g["home"] not in r or g["away"] not in r:
        return None
    margin = r[g["home"]] - r[g["away"]] + (0 if g["neutral"] else 3)
    return 1/(1+math.exp(-margin/7))


def closing(doc, field="close", provider="100"):
    # ESPN also returns an in-play provider. Only the pregame close is a benchmark.
    for item in doc["items"]:
        if item["provider"]["id"] == provider:
            try:
                return odds(*(item[s+"TeamOdds"][field]["moneyLine"]["american"]
                              for s in ("home","away")))
            except (KeyError, ValueError, TypeError):
                return None


def download(root):
    from baseball.archive import get_json
    import requests
    session = requests.Session()
    rows = {}
    for i in range(57):
        day = date(2026,11,1)+timedelta(days=i)
        for g in games(get_json(session,root,str(day),slate(day))):
            if g["margin"] is not None:
                rows[g["id"]] = g
    data = list(rows.values())
    (root/"scores.json").write_text(json.dumps(data))
    cache = {}
    for g in data:
        if g["day"] < "2026-12-15" or not g["small"]:
            continue
        if g["day"] not in cache:
            cache[g["day"]] = ratings(data,g["day"])
        p = probability(cache[g["day"]],g)
        if p is None:
            continue
        key = g["id"]
        url = f"{CORE}/events/{key}/competitions/{key}/odds"
        doc = get_json(session,root,"close-"+key,url)
        g.update(model=p, close=closing(doc))
    (root/"hoops.json").write_text(json.dumps(data))
    print(len(data),sum(g.get("close") is not None for g in data))


if __name__ == "__main__":
    download(Path(sys.argv[1]))
