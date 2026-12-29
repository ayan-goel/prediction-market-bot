"""Join source vintages, quotes, subsequent trades and cash payouts in that order."""

import csv
from collections import defaultdict
from datetime import date,datetime,timedelta
from decimal import Decimal as D
from pathlib import Path
import re
import sys

from partial.sources import (Archive, DAILY, WEEKLY, RT, TSA, NY, SERIES,
                            decision, gas, movie, stamp, weekly)
from partial.replay import chance, pair, pick, score, quote

WINDOWS={"setup":("2026-11-24","2026-11-30"),"holdout":("2026-12-01","2026-12-28")}


def verify(m,series,day):
    when=day+timedelta(days=1) if series in (DAILY,WEEKLY) else day
    if m["strike_type"]!="greater" or m["market_type"]!="binary":
        raise ValueError("only strict binary thresholds")
    cut=D(str(m["floor_strike"]))
    if series in (DAILY,WEEKLY):
        rule=(f"If average regular gas prices for United States are strictly greater than "
              f"${cut:.4f} on {when:%b %-d, %Y} according to AAA, then the market resolves to Yes.")
    elif series==TSA:
        rule=(f"If weekly average TSA airport screenings are above {cut/1000000:g} million "
              f"for the week ending {when:%B %-d, %Y}, according to the TSA, then the market resolves to Yes.")
    else:
        film=m["rules_primary"].split(" has a Tomatometer score")[0]
        rule=(f"{film} has a Tomatometer score of above {cut:g} on {day:%b %-d, %Y} "
              "at 10:00 AM ET, then the market resolves to Yes.")
    if rule!=m["rules_primary"]:
        raise ValueError(m["rules_primary"])
    return cut


def events(a,period):
    start,end=WINDOWS[period]
    groups=defaultdict(list)
    for series in SERIES:
        meta=a.get(series+"-series","/series/"+series)["series"]
        changes=a.get(series+"-fees","/series/fee_changes",series_ticker=series,show_historical="true")
        if (meta["ticker"]!=series or meta["fee_type"]!="quadratic" or
                meta["fee_multiplier"]!=1 or changes["series_fee_change_arr"]):
            raise ValueError("review fee history")
        doc=a.get(series,"/markets",series_ticker=series,status="settled",limit=1000)
        if doc["cursor"]:
            raise ValueError("incomplete discovery")
        for m in doc["markets"]:
            day=datetime.fromisoformat(m["close_time"]).astimezone(NY).date()
            if start<=str(day)<=end:
                groups[(day,series,m["event_ticker"])].append(m)
    keys=sorted(key for _,_,key in groups)
    doc=a.get(period+"-events","/events",tickers=",".join(keys),limit=100)
    detail={e["event_ticker"]:e for e in doc["events"]}
    if sorted(detail)!=keys or doc["cursor"]:
        raise ValueError("missing event details")
    for (day,series,key),ms in sorted(groups.items()):
        e=detail[key]
        if (e["series_ticker"]!=series or e.get("fee_type_override") is not None
                or e.get("fee_multiplier_override") is not None):
            raise ValueError("unexpected event or fee override")
        yield day,series,key,ms


def source(a,day,series,key,at,prices,counts):
    if series in (DAILY,WEEKLY):
        return gas(day+timedelta(days=1),prices,at)
    if series==TSA:
        return weekly(day,counts,at)
    rev,released,text=a.revision(key,at)
    data=movie(text)
    if data:
        rating,n=data
        return dict(mean=rating,sigma=4,known=rating,days=None,released=released,reviews=n,revision=rev)
    return dict(revision=rev,released=released)


def candles(a,series,key,at):
    data=a.get(f"candles/{key}",f"/series/{series}/events/{key}/candlesticks",
               start_ts=at-360,end_ts=at+60,period_interval=1)
    if data.get("adjusted_end_ts",at+60)<at+60:
        raise ValueError("candles truncated")
    return dict(zip(data["market_tickers"],data["market_candlesticks"],strict=True))


def evaluate(a,period):
    prices=a.history(DAILY)
    counts=a.history("KXTSAD")
    inputs,history,orders=[],[],[]
    gas_books=defaultdict(dict)
    for day,series,key,ms in events(a,period):
        at=decision(series,day)
        features=source(a,day,series,key,at,prices,counts) or {}
        input_row=dict(day=str(day),series=series,event=key,at=at,**features)
        inputs.append(input_row)
        if "mean" not in features:
            continue
        bars=candles(a,series,key,at)
        rows=[]
        for m in ms:
            k=m["ticker"]
            cut=verify(m,series,day)
            if not (stamp(m["open_time"])<at and stamp(m["close_time"])>at+360):
                continue
            if m["status"]!="finalized" or m["result"] not in ("yes","no") or stamp(m["settlement_ts"])<=at:
                raise ValueError("ambiguous binary payout")
            y=int(m["result"]=="yes")
            value=D(m["expiration_value"].replace(",",""))
            if D(m["settlement_value_dollars"])!=y or (value>cut)!=bool(y):
                raise ValueError("check payout "+k)
            q=quote(bars.get(k,[]),at)
            r=dict(day=str(day),series=series,event=key,at=at,ticker=k,cut=cut,p=chance(features,series,cut),
                   quote_at=q[0] if q else None,bid=q[1] if q else None,ask=q[2] if q else None,
                   yes=y,value=value)
            history.append(r)
            if q:
                rows.append(r)
        input_row.update(available=len(rows))
        if series in (DAILY,WEEKLY):
            gas_books[day][series]=(rows,bars)
        for leg in score(a,pick(rows),rows,bars,at):
            orders.append(dict(day=str(day),series=series,event=key,**leg))
    for day,books in gas_books.items():
        if not all(k in books for k in (DAILY,WEEKLY)):
            continue
        (d,db),(w,wb)=books[DAILY],books[WEEKLY]
        if not d or not w:
            continue
        legs=pair(d,w)
        for leg in score(a,legs,d+w,db|wb,decision(DAILY,day)):
            orders.append(dict(day=str(day),series="pair",event="pair-"+str(day),**leg))
    return inputs,history,orders


def run(root,period,out):
    a=Archive(root)
    inputs,history,orders=evaluate(a,period)
    for name,data in (("sources",inputs),("quotes",history),("decisions",orders)):
        cols=sorted(set().union(*(r.keys() for r in data)))
        with (out/f"{period}-{name}.csv").open("w") as f:
            w=csv.DictWriter(f,fieldnames=cols,lineterminator="\n")
            w.writeheader()
            w.writerows(data)
    for s in (*SERIES,"pair"):
        o=[r for r in orders if r["series"]==s]
        print(s,"events with input / total",sum(x["series"]==s and "mean" in x for x in inputs),
              sum(x["series"]==s for x in inputs),"quotes",sum(x["series"]==s and x["ask"] is not None for x in history),
              "selected",len(o),"retained",sum(x["retained"] for x in o),
              "printed",sum(x["supported"] for x in o),"net",sum(x["net"] for x in o if x["supported"]))


if __name__=="__main__":
    run(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]))
