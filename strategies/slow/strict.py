"""Condition the original passive trial on independent quote survival checks."""

import csv
import json
from pathlib import Path
import sys

from slow.replay import execute, maker_fee, prices, tape


def duration(q, observations, skip_gaps=False):
    # Missing minutes cannot establish continuous quote survival. Cancel on
    # the first observed change or gap, never rejoining at the old price.
    for age in range(60,3601,60):
        if skip_gaps and q["decision"]+age not in observations:
            continue
        if observations.get(q["decision"]+age) != (q["bid"],q["ask"]):
            return age
    return 3600


def evaluate(q, observations, trades, ahead, mode="cancel"):
    if mode not in ("hour","five_minute","change","cancel","confirm"):
        raise ValueError("unknown quote policy")
    if mode == "confirm" and q["decision"] != q["quote_time"]:
        return {}
    start = 65 if mode == "confirm" else 5
    stop = {"hour":3600,"five_minute":300}.get(mode,duration(q,observations,mode=="change"))
    eligible = [x for x in trades if start <= x[0] < stop]
    fills = {}
    for key,taker in (("bid","no"),("ask","yes")):
        age = execute(eligible,round(q[key]*100),taker,ahead)
        if age is not None:
            fills[key] = age
    return fills


def run(root,source,output):
    def read(name):
        return json.loads((root/(name+".json")).read_bytes())
    scenarios = ("hour","five_minute","change","cancel","confirm")
    records = []
    with source.open() as stream:
        for row in csv.DictReader(stream):
            if row["slow"] != "True":
                continue
            key,ticker=row["event"],row["ticker"]
            t=int(row["decision"])
            q = dict(decision=t,quote_time=int(row["quote_time"]),
                     bid=float(row["bid"]),ask=float(row["ask"]))
            raw=read(key)
            bars=raw["market_candlesticks"][raw["market_tickers"].index(ticker)]
            observations = {}
            for bar in bars:
                ts = bar["end_period_ts"]
                if t < ts <= t+3600:
                    mark = prices([bar],ts)
                    observations[ts] = mark[:2] if mark else None
            events=tape(read,ticker,t)
            for scenario in scenarios:
                for queue in (10,100):
                    fills=evaluate(q,observations,events,queue,scenario)
                    for side in ("bid","ask"):
                        age=fills.get(side)
                        if scenario=="hour" and bool(age)!=bool(row[f"{side}_{queue}"]):
                            raise ValueError("original fill discrepancy")
                        sign=1 if side=="bid" else -1
                        fee=maker_fee(round(q[side]*100)) if age else 0.
                        gross=sign*(int(row["yes"])-q[side]) if age else 0.
                        records.append(dict(ticker=ticker,decision=t,side=side,policy=scenario,
                                            queue=queue,survival_s=duration(q,observations),
                                            fill_s=age,fees=fee,net=round(gross-fee,4)))
    with output.open("w") as f:
        writer=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    for mode in scenarios:
        for queue in (10,100):
            group = [r for r in records if r["policy"]==mode and r["queue"]==queue]
            print(mode,queue,len(group),sum(bool(r["fill_s"]) for r in group),
                  round(sum(r["net"] for r in group),4))


if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))
