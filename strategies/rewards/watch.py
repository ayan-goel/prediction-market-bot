"""Repeated depth samples for the same incentive markets. No orders or reward credit."""

from pathlib import Path
from forward import live
from forward.feeds import ERRORS
from rewards.pool import estimate
import time


def snapshot(m,book,p,at):
    scenarios = {str(q):estimate(m,book,p,q,at) for q in (1,10,50,100)}
    return dict(ticker=m["ticker"],program=p["id"],at=at,first=live.book(book),scenarios=scenarios,
                depth=[sum(float(v) for _,v in book[k]) for k in ("yes_dollars","no_dollars")])


def run(journal):
    # Repeat a small panel. A one-off reward estimate cannot measure how often
    # the thin side clears the target or how quickly incentives disappear.
    if time.time() >= live.stamp("2027-01-01T05:00:00Z"):
        return
    import csv
    with Path(__file__).with_name("sample.csv").open() as file:
        rows = list(csv.DictReader(file))
    programs,_ = live.get(live.API+"/incentive_programs?status=active&type=liquidity&limit=10000")
    available = {p["market_ticker"]:p for p in programs["incentive_programs"]}
    for row in rows:
        key = row["ticker"]
        if key not in available or float(row["100"])<=0:
            continue
        try:
            m = live.get(f"{live.API}/markets/{key}")[0]["market"]
            if m["status"]!="active" or m["ticker"]!=key:
                continue
            data,at = live.get(f"{live.API}/markets/{key}/orderbook?depth=0",live_book=True)
            journal.append("reward_panel",snapshot(m,data["orderbook_fp"],available[key],at))
        except ERRORS as exc:
            print("pool data unavailable",key,type(exc).__name__,flush=True)
