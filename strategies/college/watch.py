"""Forward college observations. Never infer past availability from a final box."""

from datetime import datetime, timedelta
import gzip
import json
from pathlib import Path
import time

from college import availability
from college.hoops import NY, ESPN, slate, ratings
from college.fit import team_form, features, predict, enriched
from fair import sports
from forward import live, deadline
from forward.feeds import ERRORS, eligible
from slow.paper import terms

BOOKS = "15,30,75,68,69,79,123,71,76,83,347,1863"


def rotation(doc, team, now):
    if not doc["header"]["competitions"][0]["status"]["type"]["completed"]:
        return None
    players = next((r for r in doc["boxscore"].get("players",[]) if r["team"]["id"]==team),None)
    if not players:
        return None
    box = players["statistics"][0]
    idx = box["keys"].index("minutes")
    minutes = {a["athlete"]["id"]:int(a["stats"][idx]) for a in box["athletes"]
               if a.get("stats") and a["stats"][idx].isdigit()}
    starters = [a["athlete"]["id"] for a in box["athletes"] if a.get("starter")]
    plays = [p for p in doc.get("plays",[]) if p.get("wallclock") and live.stamp(p["wallclock"])<=now]
    names = {a["athlete"]["displayName"]:minutes[a["athlete"]["id"]]
             for a in box["athletes"] if a["athlete"]["id"] in minutes}
    return dict(starters=starters,minutes=minutes,player_minutes=names,play_count=len(plays),
                last_play=max((p["wallclock"] for p in plays),default=None))


def paired(p, consensus, q, now):
    # Both independent signals must clear spread, fee and buffer on the same side.
    if consensus is None:
        return None
    a,b = [live.choose([dict(q,probability=prob)],now) for prob in (p,consensus)]
    return a if a and a==b else None


def history(journal, today):
    # The local seed is optional. A clean checkout can rebuild from public slates.
    seed = journal.path.parent/"seed.json.gz"
    past = json.loads(gzip.decompress(seed.read_bytes())) if seed.exists() else []
    dates = set()
    for row in journal.rows:
        if row["kind"] == "ncaa_slate":
            past.extend(row["data"]["games"])
            dates.add(row["data"]["day"])
    start = datetime(2026,12,27).date() if seed.exists() else datetime(2026,11,1).date()
    for i in range((today-start).days-1):
        day = start+timedelta(days=i)
        if str(day) in dates:
            continue
        doc, at = live.get(slate(day))
        rows = [g for g in enriched(doc) if g["margin"] is not None]
        journal.append("ncaa_slate",dict(day=str(day),received=at,games=rows))
    return list({g["id"]:g for g in past}.values())


def context(g):
    url = ESPN+"/summary?event="
    doc, at = live.get(url+g["id"])
    c = doc["header"]["competitions"][0]
    if c["status"]["type"]["state"] != "pre" or live.stamp(c["date"])!=g["start"]:
        raise ValueError("game no longer scheduled")
    data = dict(received=at,projection=doc.get("predictor"),injuries={},previous={})
    for group in doc.get("injuries",[]):
        data["injuries"][group["team"]["id"]] = [
            [x["athlete"]["id"],x["date"],x["status"]] for x in group["injuries"]
            if x.get("date") and live.stamp(x["date"])<=at]
    for group in doc.get("lastFiveGames",[]):
        team = group["team"]["id"]
        old = [x for x in group["events"] if live.stamp(x["gameDate"]) < at-12*3600]
        if old:
            prev = max(old,key=lambda x:x["gameDate"])["id"]
            try:
                raw,got = live.get(url+prev)
                data["previous"][team] = dict(event=prev,received=got,box=rotation(raw,team,got))
            except ERRORS:
                continue
    return data


def run(journal, publish):
    now = time.time()
    day = datetime.fromtimestamp(now,NY).date()
    past = history(journal,day)
    try:
        availability_by_team,availability_at = availability.snapshot()
    except ERRORS:
        availability_by_team,availability_at = {},None
    previous = {r["data"]["event"]:r["data"].get("context") for r in journal.rows
                if r["kind"]=="forecast" and r["data"].get("category")=="college"}
    weights = json.loads(Path(__file__).with_name("weights.json").read_text())
    seen = {r["data"]["event"] for r in journal.rows if r["kind"]=="forecast"}
    markets = live.get(live.API+"/markets?series_ticker=KXNCAAMBGAME&status=open&limit=1000")[0]
    listed = {m["ticker"]:m for m in markets["markets"]}
    for row in journal.rows:
        if row["kind"]=="college_line" and row["data"].get("context"):
            previous[row["data"]["event"]] = row["data"]["context"]
    for offset in (0,1):
        target = day+timedelta(days=offset)
        doc, observed = live.get(slate(target))
        names = {t["id"]:availability.slug(t["team"]["displayName"]) for event in doc["events"]
                 for t in event["competitions"][0]["competitors"]}
        games = [g for g in enriched(doc) if g["small"] and g["ticker"] in listed and
                 g["margin"] is None and now+600 < g["start"] < min(now+36*3600,deadline.STOP-14400)]
        if not games:
            continue
        r,form = ratings(past,str(target)),team_form(past,str(target))
        url = f"https://api.actionnetwork.com/web/v2/scoreboard/ncaab?periods=event&date={target:%Y%m%d}&bookIds={BOOKS}"
        try:
            feed, received = live.get(url)
            refs = sports("ncaab",feed["games"],{},received)
        except ERRORS:
            refs,received = {},None
        for g in sorted(games,key=lambda x:x["start"]):
            key,ticker = g["key"],g["ticker"]
            m = listed[ticker]
            x = features(g,r,form)
            if not x or m["event_ticker"] != key or not m["rules_primary"].startswith(
                    f"If {m['yes_sub_title']} wins the ") or "men's college basketball" not in m["rules_primary"]:
                continue
            try:
                first = key not in seen
                if first and (not eligible(m,time.time()) or g["start"] < time.time()+1800):
                    continue
                if first:
                    terms(m)
                old = previous.get(key)
                refresh = first or g["start"]-time.time()<3600 or not old or any(
                    "player_minutes" not in (v["box"] or {}) for v in old["previous"].values())
                extra = context(g) if refresh else None
                if extra:
                    previous[key] = extra
                statuses = {}
                load = {}
                for side in ("home","away"):
                    team = g[side]
                    status = availability_by_team.get(names[team])
                    box = ((extra or old)["previous"].get(team,{}).get("box") or {})
                    if status is not None and "player_minutes" in box:
                        statuses[side] = status
                        load[side] = availability.burden(status,box["player_minutes"])
                q = live.depth(ticker)
                if not q or q["received"]>=g["start"]-300:
                    continue
                ref,start,n = refs.get("K:"+ticker,(None,None,0))
                if start!=g["start"] or not received or q["received"]-received>180:
                    ref,n = None,0
                p = predict(x,weights)
                q.update(ticker=ticker,probability=p,rule=m["rules_primary"],volume=m["volume_24h_fp"],
                         close=live.stamp(m["close_time"]))
                # Save a separate sensitivity estimate. Do not retroactively change
                # the frozen primary prediction or trade on an untested correction.
                adjusted = None
                if len(load)==2:
                    change = max(-.04,min(.04,.02*(load["away"]-load["home"])))
                    adjusted = min(.999,max(.001,p+change))
                data = dict(event=key,start=g["start"],game=g["id"],features=x,context=extra,
                            availability_at=availability_at,statuses=statuses,availability_p=adjusted,
                            slate_received=observed,books=n,consensus=ref,book_received=received,quotes=[q])
                if first:
                    publish(dict(data,category="college",model="adjusted-box-v2",
                                 order=paired(p,ref,q,time.time())))
                    seen.add(key)
                else:
                    journal.append("college_line",data)
            except ERRORS as exc:
                print("college unavailable",key,type(exc).__name__,flush=True)
