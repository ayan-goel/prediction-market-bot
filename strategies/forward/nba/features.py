"""Point-in-time rotation, bulletin and price features for the evening NBA study."""

from collections import defaultdict
import csv
from datetime import date, datetime, time
import json
from pathlib import Path
import re
from statistics import mean
import sys
import unicodedata

from college.hoops import closing
from forward.nba.history import TERMS, NY, ticker, tip

WEIGHTS = {"Out":1., "Doubtful":.8, "Questionable":.5, "Probable":.1, "Available":0.}
COLUMNS = ["margin_form","rest","travel","missing_minutes","missing_starts","missing_points"]


def norm(name):
    return re.sub("[^a-z]", "", unicodedata.normalize("NFKD", name).lower())


def issued_before(day, issue, created):
    if created is None or created.tzinfo is None:
        return False
    generated = created.astimezone(NY)
    return (issue.date()==day==generated.date() and issue.time()<=time(17,40)
            and generated.time()<=time(17,45) and abs((issue-generated).total_seconds())<=300)


def bulletin(rows, day):
    reports = defaultdict(dict)
    active = game = team = None
    for calendar, matchup, club, player, status in rows:
        if calendar:
            active = calendar == day.strftime("%m/%d/%Y")
            game = team = None
        if not active:
            continue
        if matchup:
            game = matchup
            team = None
        if club:
            team = club
        if not team or not game:
            continue
        if status not in WEIGHTS or "," not in player:
            # Unsubmitted rows and split names are unknown, never "healthy".
            reports[game][team] = None
            continue
        last,first = player.split(",",1)
        values = reports[game].setdefault(team,{})
        if values is not None:
            values[norm(first+" "+last)] = WEIGHTS[status]
    return reports


def columns(page):
    # The PDF places each word independently. Read the five table columns by
    # position, retaining player status only and omitting the reason column.
    groups = defaultdict(list)
    def visit(text, matrix, pos, font, size):
        x,y = pos[4],pos[5]
        if 80 < y < 535 and x < 665 and text.strip():
            groups[round(y,1)].append((x,text.strip()))
    text = page.extract_text(visitor_text=visit)
    for y in sorted(groups):
        cells = [[],[],[],[],[]]
        for x,word in sorted(groups[y]):
            if x < 100:
                cells[0].append(word)
            elif x >= 195:
                col = 1 + (x>=260) + (x>=420) + (x>=580)
                cells[col].append(word)
        if cells[0]==["Game","Date"] or not any(cells):
            continue
        yield tuple(" ".join(c) for c in cells)


def read_pdf(path, day):
    from pypdf import PdfReader
    reader = PdfReader(path)
    stamp = " ".join(reader.pages[0].extract_text().split())
    match = re.search(r"Report: (\d+/\d+/\d+ \d+:\d+ [AP]M)", stamp)
    if not match:
        return None
    issue = datetime.strptime(match[1], "%m/%d/%y %I:%M %p").replace(tzinfo=NY)
    created = reader.metadata.creation_date
    if not issued_before(day,issue,created):
        return None
    rows = (row for page in reader.pages for row in columns(page))
    return dict(issued=int(issue.timestamp()),created=int(created.timestamp()),reports=bulletin(rows,day))


def prior(history,day,absences,location):
    # Roster exposure is weighted by the last ten *team games*, including
    # zero minutes for missed games. Never substitute the actual starters.
    games = [r for r in history if r["day"] < day][-10:]
    if len(games)<8:
        return None
    loss = [sum(absences.get(k,0.)*stats[i] for g in games for k,stats in g["players"].items())
            /len(games) for i in range(3)]
    rest = min(5,(day-games[-1]["day"]).days)
    return [mean(g["margin"] for g in games),rest,int(games[-1]["location"]!=location),*loss]


def point(rows,at):
    recent = [r for r in rows if at-600 <= r["end_period_ts"] <= at]
    if not recent:
        return None
    r = max(recent,key=lambda x:x["end_period_ts"])
    b,a = [(r.get(k) or {}).get("close", (r.get(k) or {}).get("close_dollars"))
           for k in ("yes_bid","yes_ask")]
    if b and a and 0<float(b)<float(a)<1:
        return (float(b)+float(a))/2,r["end_period_ts"]


def add_player(players,name,minutes,starter,points):
    # The archive includes unnamed zero-minute roster placeholders. An
    # unidentified active player would invalidate the availability estimate.
    if not name:
        if minutes or starter or points:
            raise ValueError("unidentified active player")
        return
    players[norm(name)] = (minutes or 0, int(bool(starter)), points or 0)


def boxes(root):
    import duckdb
    rows = duckdb.sql(f"""select game_id,season,game_date_time,team_abbreviation,home_away,
        team_display_name,team_score,athlete_display_name,minutes,starter,points
        from read_parquet('{root}/player_box_*.parquet',union_by_name=true)
        where season_type=2 order by game_date_time, game_id, team_abbreviation, athlete_id""").fetchall()
    fixtures={}
    for gid,season,start,code,side,name,score,player,minutes,starter,points in rows:
        g = fixtures.setdefault(gid,dict(start=start.astimezone(NY),season=season))
        club = g.setdefault(side,dict(code=code,name=name,score=score,players={}))
        add_player(club["players"],player,minutes,starter,points)
    return fixtures


def quotes(root,markets,key,dt,won):
    m=markets.get(key)
    if m is None:
        p=root/"recent"/f"{key}.json"
        if not p.exists():
            return {}
        m=json.loads(p.read_bytes())["market"]
    if m["ticker"]!=key or m["status"]!="finalized" or m["result"] not in ("yes","no"):
        return {}
    if int(m["result"]=="yes")!=won or float(m["settlement_value_dollars"])!=won:
        raise ValueError(f"settlement mismatch for {key}")
    path=root/"bars"/f"{key}.json"
    if not path.exists():
        return {}
    payload=json.loads(path.read_bytes())
    if payload.get("ticker",key)!=key:
        raise ValueError("wrong candle ticker")
    result={}
    for name,at in [("early",dt.replace(hour=16,minute=0).timestamp()),
                    ("mid",dt.replace(hour=18,minute=0).timestamp()),("late",dt.timestamp()-60)]:
        q=point(payload["candlesticks"],at)
        if q and q[1] >= tip(m["open_time"]).timestamp():
            result[name],result[name+"_at"]=q
    return result


def observations(root, pdfs):
    import duckdb
    markets = {m["ticker"]:m for f in root.glob("markets-*.json")
               for m in json.loads(f.read_bytes())["markets"]}
    spreads = {gid:(line,tip(at),tip(start),n) for gid,line,at,start,n in duckdb.sql(
        f"""select game_id,home_point,snapshot,commence_time,n_books from '{root}/close.parquet'
        where match_method='exact' and n_books>=3""").fetchall()}
    history=defaultdict(list)
    for gid,g in boxes(root).items():
        if "home" not in g or "away" not in g:
            continue
        h,a,dt=g["home"],g["away"],g["start"]
        day = dt.date()
        margin = h["score"]-a["score"]
        if day in pdfs and dt.hour>=19 and margin:
            data=pdfs[day]
            key=ticker(day,a["code"],h["code"])
            matchup="@".join(TERMS.get(t["code"],t["code"]) for t in (a,h))
            injuries=data["reports"].get(matchup,{})
            stats=[]
            for t in (h,a):
                name=t["name"]
                unavailable=injuries.get(name)
                if not unavailable:
                    break
                x=prior(history[g["season"],t["code"]],day,unavailable,h["code"])
                if x is None:
                    break
                stats.append(x)
            if len(stats)==2:
                row = dict(day=str(day),id=gid,ticker=key,tip=int(dt.timestamp()),
                           issued=data["issued"],created=data["created"],margin=margin,
                           **{k:round(x-y,6) for k,x,y in zip(COLUMNS,*stats,strict=True)})
                if gid in spreads:
                    handicap,at,start,n=spreads[gid]
                    if abs((start-dt).total_seconds())<=900 and 0<(dt-at).total_seconds()<=3600:
                        row.update(spread=-handicap,spread_at=int(at.timestamp()),n_books=n)
                row.update(quotes(root,markets,key,dt,int(margin>0)))
                odds = root/"odds"/f"{gid}.json"
                if odds.exists():
                    row["dk"]=closing(json.loads(odds.read_bytes()))
                yield row
        # Update only after feature construction. The target box is never
        # consulted for player availability, rest or travel for this game.
        for team,diff in ((h,margin),(a,-margin)):
            history[g["season"],team["code"]].append(dict(day=day,margin=diff,location=h["code"],
                                                          players=team["players"]))


def daily_report(path):
    day = date.fromisoformat(path.stem)
    data = read_pdf(path,day)
    fallback = path.parent.parent/"earlier"/path.name
    if not data and fallback.exists():
        data = read_pdf(fallback,day)
    return day,data


def build(root,out):
    from concurrent.futures import ProcessPoolExecutor

    # Dates are independent. Iterate in calendar order so worker timing
    # cannot change the ordering of observations.
    with ProcessPoolExecutor(max_workers=3) as pool:
        files = sorted((root/"injuries").glob("*.pdf"))
        pdfs = {day:doc for day,doc in pool.map(daily_report,files) if doc}
    rows=list(observations(root,pdfs))
    print(len(pdfs),"dated reports",len(rows),"usable games")
    with out.open("w") as f:
        w=csv.DictWriter(f,fieldnames=sorted(set().union(*(r.keys() for r in rows))),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    build(Path(sys.argv[1]),Path(sys.argv[2]))
