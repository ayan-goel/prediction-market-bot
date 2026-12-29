"""Independent ledger check with whole-date uncertainty and printed-size evidence."""

from collections import defaultdict
import csv
from datetime import datetime
from decimal import Decimal as D
import json
from pathlib import Path
import sys

import numpy as np

from partial.sources import Archive,DAILY


def verify_cash(q,d):
    yes = d["side"]=="yes"
    price = D(q["ask"]) if yes else 1-D(q["bid"])
    # Work in ten-thousandths, independently of the simulation's Decimal rate.
    units=int(price*10000)
    fee=D((7*units*(10000-units)+999999)//1000000)/10000
    cash=int(int(q["yes"])==yes)-price-fee
    if (price,fee,cash)!=(D(d["price"]),D(d["fee"]),D(d["net"])):
        raise ValueError("reconciliation failed")
    return cash


def totals(rows):
    groups=defaultdict(list)
    for d in rows:
        groups[d["event"]].append(d)
    out=dict(selected=len(groups))
    daily=defaultdict(float)
    for field in ("retained","supported"):
        # Count a basket only if all legs clear the same check. Never book
        # an unmatched leg as an arbitrage or assume atomic execution.
        good=[g for g in groups.values() if all(x[field]=="True" for x in g)]
        net=sum((D(x["net"]) for g in good for x in g),D(0))
        out[field]=len(good)
        out[field+"_net"]=float(net) if good else None
        if field=="supported":
            for g in good:
                daily[g[0]["day"]]+=sum(float(x["net"]) for x in g)
            out["wins"]=sum(sum(D(x["net"]) for x in g)>0 for g in good)
            out["stressed_net"]=float(net-D(".01")*sum(map(len,good))) if good else None
    out["dates"]=len(daily)
    if len(daily)>=10:
        values=list(daily.values())
        draws=np.random.default_rng(1229).choice(values,size=(10000,len(values)))
        out["interval"]=np.quantile(draws.sum(axis=1),[.025,.975]).tolist()
    return out


def load(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def evidence(root,d,at):
    trades=[]
    for page in range(10):
        doc=json.loads((root/"trades"/f"{d['ticker']}-{page}.json").read_bytes())
        for t in doc["trades"]:
            ts=datetime.fromisoformat(t["created_time"]).timestamp()
            side=d["side"]
            if (at+60<ts<=at+360 and t["ticker"]==d["ticker"] and t["is_block_trade"] is False
                    and t["taker_outcome_side"]==side and t["taker_book_side"]==("bid" if side=="yes" else "ask")
                    and 0<D(t[side+"_price_dollars"])<=D(d["price"])):
                trades.append((D(t["count_fp"]),ts,t["trade_id"],t[side+"_price_dollars"]))
        if not doc["cursor"]:
            break
    size,ts,uid,price=max(trades,default=(D(0),None,None,None))
    if (size>=1)!=(d["supported"]=="True"):
        raise ValueError("trade evidence mismatch")
    return dict(ticker=d["ticker"],check=at+60,largest_trade=size,trade_id=uid,at=ts,price=price)


def run(root,folder):
    archive=Archive(root)
    # Only publish past observations and timestamps, never raw articles.
    # Include days with late releases so exclusions can be reproduced.
    with (folder/"readings.csv").open("w") as stream:
        writer=csv.writer(stream,lineterminator="\n")
        writer.writerow(["series","date","value","published_by"])
        for series in (DAILY,"KXTSAD"):
            for day,reading in sorted(archive.history(series).items()):
                writer.writerow([series,day,reading.value,reading.released])
    audit=[]
    summary={}
    for period in ("setup","holdout"):
        sources=load(folder/f"{period}-sources.csv")
        ledger=load(folder/f"{period}-decisions.csv")
        quotes=load(folder/f"{period}-quotes.csv")
        by_ticker={q["ticker"]:q for q in quotes}
        if len(by_ticker)!=len(quotes):
            raise ValueError("duplicate quote")
        for r in sources:
            if r["released"] and float(r["released"])>=int(r["at"]):
                raise ValueError("future input")
        for d in ledger:
            q=by_ticker[d["ticker"]]
            verify_cash(q,d)
            if not 0<=int(q["at"])-int(q["quote_at"])<=300:
                raise ValueError("invalid price time")
            if d["retained"]=="True":
                audit.append(dict(period=period,**evidence(root,d,int(q["at"]))))
        summary[period]={}
        for s in ["KXAAAGASD","KXAAAGASW","KXTSAW","KXRT","pair"]:
            data=totals([d for d in ledger if d["series"]==s])
            paired=[q for q in quotes if q["series"]==s and q["ask"]]
            data["quotes"]=len(paired)
            if paired:
                for k in ("model","market"):
                    def prediction(q):
                        return float(q["p"]) if k=="model" else (float(q["ask"])+float(q["bid"]))/2
                    data[k+"_brier"]=sum((prediction(q)-int(q["yes"]))**2 for q in paired)/len(paired)
            summary[period][s]=data
    (folder/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
    with (folder/"prints.csv").open("w") as f:
        w=csv.DictWriter(f,fieldnames=list(audit[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(audit)


if __name__=="__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]))
