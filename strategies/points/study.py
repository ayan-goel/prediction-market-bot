"""Replay predeclared player milestones using only public, unauthenticated market data."""

from collections import Counter,defaultdict
import csv
from datetime import datetime
from decimal import Decimal as D
import json
from pathlib import Path
import sys

from forward.nba.history import BASE, HOOP, TERMS, cache
from points.reaction import Play,contract,fee,offer,opportunities,printed

SERIES="KXNBAPTS"
DATES={"setup":("2026-11-23","2026-11-30"),"holdout":("2026-12-01","2026-12-27")}


def slates(path,period):
    import duckdb
    start,end=DATES[period]
    sql=f"""select game_id,game_date,away_team_abbrev,home_team_abbrev,game_play_number,
            wallclock,away_score,home_score,away_team_id,team_id,scoring_play,score_value,
            athlete_id_1,athlete_name_1 from read_parquet(?)
            where season_type=2 and game_date between ? and ?
            order by game_date,game_id,game_play_number"""
    result={}
    for gid,day,away,home,seq,wall,*rest in duckdb.execute(sql,[str(path),start,end]).fetchall():
        key=f"{SERIES}-{day:%y%b%d}{TERMS.get(away,away)}{TERMS.get(home,home)}".upper()
        row=result.setdefault(key,dict(day=day,id=gid,plays=[]))
        if row["id"]!=gid:
            raise ValueError("ambiguous matchup")
        if wall:
            row["plays"].append(Play(seq,datetime.fromisoformat(wall).timestamp(),*rest))
    return result


def batches(rows,limit=60):
    # Keep each batch below Kalshi's 10,000-candle limit even for sparse tapes.
    batch=[]
    for r in sorted(rows,key=lambda x:(x["decision"],x["ticker"])):
        if batch and (len(batch)>=limit or r["decision"]-batch[0]["decision"]>120*60):
            yield batch
            batch=[]
        batch.append(r)
    if batch:
        yield batch


def candidates(games,get,counts):
    listings={}
    keys=list(games)
    for i in range(0,len(keys),12):
        subset=keys[i:i+12]
        data=get(f"events-{i}","/events",tickers=",".join(subset),limit=100,with_nested_markets="true")
        if data["cursor"]:
            raise ValueError("truncated discovery")
        for event in data["events"]:
            key=event["event_ticker"]
            if key not in subset or key in listings or event["series_ticker"]!=SERIES:
                raise ValueError("event mismatch")
            if event.get("fee_type_override") is not None or event.get("fee_multiplier_override") is not None:
                raise ValueError("fee override needs review")
            listings[key]=event
    counts["matched_games"]=len(listings)
    for key,e in listings.items():
        g=games[key]
        levels={}
        ms={m["ticker"]:m for m in e["markets"]}
        counts["contracts"]+=len(ms)
        for m in ms.values():
            pair=contract(m,g["day"],key)
            if pair:
                if pair in levels:
                    raise ValueError("duplicate scorer and level")
                levels[pair]=(m["ticker"],datetime.fromisoformat(m["open_time"]).timestamp())
        counts["rule_matches"]+=len(levels)
        for k,(signal,decision) in opportunities(g["plays"],levels).items():
            # Use actual close only as a trading-hours check at each boundary.
            m=ms[k]
            close=datetime.fromisoformat(m["close_time"]).timestamp()
            yield dict(event=key,ticker=k,signal=signal,decision=decision,close=close,
                       state="closed" if decision>=close else "unpriced",
                       ask=None,second=None,fee=None,printed=False,payout=None,net=None),m


def support(get,row):
    t,k=row["decision"]+60,row["ticker"]
    cursor=""
    for i in range(10):
        data=get(f"trades-{k}-{i}","/markets/trades",ticker=k,limit=1000,
                 min_ts=t,max_ts=t+61,cursor=cursor)
        if printed(data["trades"],k,t,row["ask"]):
            return True
        cursor=data["cursor"]
        if not cursor:
            return False
    raise ValueError("incomplete trade archive")


def evaluate(get,row,m,candles):
    t=row["decision"]
    price=row["ask"]=offer(candles,t)
    if not price:
        row["state"]="no_ask" if any(c["end_period_ts"]==t for c in candles) else "missing"
        return
    row["fee"]=fee(price)
    if 1-price-row["fee"] < D(".03"):
        row["state"]="too_expensive"
        return
    if t+60>=row["close"]:
        row["state"]="closed_after_signal"
        return
    later=row["second"]=offer(candles,t+60)
    if not later or later>price:
        row["state"]="missing_or_worse"
        return
    row["state"]="survived"
    row["printed"]=support(get,row)
    if m["status"]=="finalized" and m["result"] in ("yes","no"):
        y=int(m["result"]=="yes")
        if D(m["settlement_value_dollars"])!=y:
            raise ValueError("payout mismatch")
        row["payout"]=y
        if row["printed"]:
            row["net"]=y-price-row["fee"]


def run(root,period,out):
    import requests
    session=requests.Session()
    cache(session,root/"plays.parquet",HOOP+"/pbp/parquet/play_by_play_2027.parquet")
    def get(name,path,**params):
        return json.loads(cache(session,root/period/(("scoring-" if name.startswith("bars-") else "")+name+".json"),BASE+path,**params))
    series=get("series",f"/series/{SERIES}")["series"]
    changes=get("fees","/series/fee_changes",series_ticker=SERIES,show_historical="true")
    if (series["ticker"]!=SERIES or series["fee_type"]!="quadratic" or
            series["fee_multiplier"]!=1 or changes["series_fee_change_arr"]):
        raise ValueError("unknown fee regime")
    games=slates(root/"plays.parquet",period)
    counts=Counter(games=len(games))
    signals=list(candidates(games,get,counts))
    rows=[r for r,_ in signals]
    ms={r["ticker"]:m for r,m in signals}
    counts.update({"triggers":len(rows),"games_with_trigger":len({r["event"] for r in rows})})
    print(period,dict(counts),flush=True)
    if not rows:
        raise ValueError("no qualifying triggers")
    for i,batch in enumerate(batches(r for r in rows if r["state"]=="unpriced")):
        tickers=[r["ticker"] for r in batch]
        data=get(f"bars-{i}","/markets/candlesticks",market_tickers=",".join(tickers),
                 start_ts=batch[0]["decision"]-60,end_ts=batch[-1]["decision"]+60,period_interval=1)
        books={x["market_ticker"]:x["candlesticks"] for x in data["markets"]}
        if not set(books)<=set(tickers) or len(books)!=len(data["markets"]):
            raise ValueError("price response mismatch")
        for r in batch:
            evaluate(get,r,ms[r["ticker"]],books.get(r["ticker"],[]))
    counts.update(r["state"] for r in rows)
    counts["supported"]=sum(r["printed"] for r in rows)
    counts["supported_games"]=len({r["event"] for r in rows if r["printed"]})
    counts["unresolved"]=sum(r["printed"] and r["net"] is None for r in rows)
    print(period,dict(counts))
    out.mkdir(exist_ok=True,parents=True)
    with (out/f"{period}.csv").open("w") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    (out/f"{period}.json").write_text(json.dumps(counts,indent=2,sort_keys=True)+"\n")


if __name__=="__main__":
    run(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]))
