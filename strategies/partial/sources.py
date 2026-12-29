"""Conservative point-in-time inputs from finalized daily readings and dated revisions."""

from datetime import date, datetime, time, timedelta
from decimal import Decimal as D
import json
from pathlib import Path
import re
from statistics import mean, median, stdev
from typing import NamedTuple
from zoneinfo import ZoneInfo

import requests

from forward.nba.history import BASE,cache

NY=ZoneInfo("America/New_York")
DAILY="KXAAAGASD"
WEEKLY="KXAAAGASW"
TSA="KXTSAW"
RT="KXRT"
SERIES=(DAILY,WEEKLY,TSA,RT)
PAGES=dict(ANG=63863443,AVE=66131620,DUNE=73705922,FOC=78569185,FUR=80231658,HEX=80927127,
           JUM=78227883,MRI=78445766,VIO=80191927,WER=78954221,ZER=78307150)


class Reading(NamedTuple):
    value:D
    released:float


def asof(row, at):
    return row.value if row and row.released < at else None


def decision(series,day):
    return int(datetime.combine(day,time(9 if series==RT else 19),NY).timestamp())


def gas(day,history,at):
    values=[asof(history.get(day-timedelta(days=i)),at) for i in range(1,30)]
    if None in values:
        return None
    changes=[float(a-b) for a,b in zip(values,values[1:])]
    return dict(mean=float(values[0])+mean(changes[:3]),sigma=max(.005,stdev(changes)),
                known=float(values[0]),days=29,
                released=max(history[day-timedelta(days=i)].released for i in range(1,30)))


def weekly(day,history,at):
    counts=[]
    used=[]
    missing=[]
    for lag in range(7):
        d=day-timedelta(days=lag)
        x=asof(history.get(d),at)
        if x is None:
            missing.append(d)
        else:
            counts.append(x)
            used.append(d)
    if len(counts)<5 or not missing:
        return None
    total=sum(counts)
    for d in missing:
        prior=[d-timedelta(weeks=i) for i in range(1,5)]
        prior=[p for p in prior if asof(history.get(p),at) is not None]
        if len(prior)<2:
            return None
        used.extend(prior)
        total+=median(history[p].value for p in prior)
    return dict(mean=float(total/7),sigma=200000*len(missing)/7,known=int(sum(counts)),
                days=len(counts),released=max(history[p].released for p in used))


def movie(text):
    # Only literal critic scores in the historical revision. Rendering a
    # transcluded template today risks substituting a later score.
    match=re.search(r"Rotten Tomatoes(?:\]\])?[, ]+([0-9]{1,3})% of (\d+) critics",text,re.I)
    if not match:
        match=re.search(r"\{\{(?:RT|Rotten Tomatoes) prose\|(\d{1,3})\|[0-9.]+\|(\d+)(?:\||\})",text,re.I)
    if match:
        rating,n=map(int,match.groups())
        if rating<=100 and n>=30:
            return rating,n
    return None


def stamp(s):
    dt=datetime.fromisoformat(s)
    if dt.tzinfo is None:
        raise ValueError("missing time zone")
    return dt.timestamp()


class Archive:
    def __init__(self,root):
        self.root=Path(root)
        self.session=requests.Session()
        self.session.headers["User-Agent"]="KalshiResearch/1 (https://github.com/ayan-goel/prediction-market-bot)"

    def get(self,key,path,**params):
        url=path if path.startswith("https://") else BASE+path
        return json.loads(cache(self.session,self.root/(key+".json"),url,**params))

    def history(self,series):
        history={}
        for i in (0,1):
            data=(self.get(series+"-0","/historical/markets",series_ticker=series,limit=1000)
                  if not i else self.get(series,"/markets",series_ticker=series,status="settled",limit=1000))
            for m in data["markets"]:
                if m["status"]!="finalized" or not m["expiration_value"] or not m["settlement_ts"]:
                    continue
                day=datetime.strptime(m["event_ticker"].split("-")[1],"%y%b%d").date()
                value=D(m["expiration_value"].replace(",",""))
                released=stamp(m["settlement_ts"])
                if day in history:
                    if value!=history[day].value:
                        raise ValueError("conflicting daily readings")
                    released=max(released,history[day].released)
                history[day]=Reading(value,released)
        return history

    def revision(self,key,at):
        page=PAGES[key.split("-")[1]]
        cutoff=datetime.fromtimestamp(at-900,NY).astimezone(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%M:%SZ")
        doc=self.get("wiki/"+key,"https://en.wikipedia.org/w/api.php",action="query",format="json",
                     prop="revisions",pageids=page,rvstart=cutoff,rvlimit=1,rvslots="main",
                     rvprop="ids|timestamp|content")
        latest=doc["query"]["pages"][str(page)]["revisions"][0]
        released=stamp(latest["timestamp"])
        if released>at-900:
            raise ValueError("revision after decision")
        text=latest["slots"]["main"]["*"]
        return latest["revid"],released,text
