"""Snapshot estimates, never income. No access to exchange reward accounts."""

import csv
from datetime import datetime
from decimal import Decimal
import json
import math
from pathlib import Path
from statistics import median
import sys


def share(levels, units, target=1000, discount=.5):
    # Join behind existing orders. Only quantity inside target depth is eligible.
    # The reference is set after adding our size, at one fifth of the target.
    if not levels or sum(q for _,q in levels)+units < target:
        return 0
    best, ahead = levels[0]
    own = min(units,max(0,target-ahead))
    if not own:
        return 0
    used = 0
    counted = []
    ref = None
    for price, qty in [(best,ahead+own),*levels[1:]]:
        qty = min(qty,target-used)
        counted.append((price,qty))
        used += qty
        if ref is None and used >= target/5:
            ref = price
        if used >= target:
            break
    return own/sum(q*discount**max(0,ref-p) for p,q in counted)


def ticks(price,ranges):
    p = Decimal(price)
    return int(sum(max(0,min(p,Decimal(r["end"]))-Decimal(r["start"]))/Decimal(r["step"])
                   for r in ranges))


def estimate(m,book,program,units,now):
    start,end = [datetime.fromisoformat(program[k]).timestamp() for k in ("start_date","end_date")]
    if not start <= now < end:
        return 0
    scores = []
    for side in ("yes_dollars","no_dollars"):
        levels = [(ticks(p,m["price_ranges"]),float(q)) for p,q in reversed(book[side])]
        if not levels or sum(q for _,q in levels)+units < float(program["target_size_fp"]):
            return 0
        scores.append(share(levels,units,float(program["target_size_fp"]),
                            program["discount_factor_bps"]/10000))
    # Optimistic scenario: the book, queue priority and quote size never change
    # and all remaining seconds count. The pool unit is one hundredth of a cent.
    dollars = sum(scores)/2*program["period_reward"]/10000*(end-now)/(end-start)
    return math.floor(dollars*100)/100 if dollars>=1 else 0


def analyze(root, out):
    data = json.loads((root/"active.json").read_bytes())
    programs = {p["market_ticker"]:p for p in data["incentive_programs"]}
    rows = []
    for path in sorted((root/"lip").glob("K*.json")):
        m = json.loads(path.read_bytes())["market"]
        ticker = m["ticker"]
        bp = path.with_name("book-"+path.name)
        if not bp.exists():
            continue
        book = json.loads(bp.read_bytes())["orderbook_fp"]
        if not book["yes_dollars"] or not book["no_dollars"]:
            continue
        b,n = [float(book[k][-1][0]) for k in ("yes_dollars","no_dollars")]
        if not 0 < b < 1-n:
            continue
        row = dict(ticker=ticker,received=bp.stat().st_mtime,volume=m["volume_24h_fp"],
                   bid=b,ask=round(1-n,4),pool=programs[ticker]["period_reward"]/10000)
        for size in (1,10,100):
            row[str(size)] = estimate(m,book,programs[ticker],size,row["received"])
        rows.append(row)
    with out.open("w") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(programs),"pools",len(rows),"quiet two-sided")
    for k in ("1","10","100"):
        values = [r[k] for r in rows]
        print(k, sum(v>0 for v in values),median(values),max(values))


if __name__ == "__main__":
    analyze(Path(sys.argv[1]),Path(sys.argv[2]))
