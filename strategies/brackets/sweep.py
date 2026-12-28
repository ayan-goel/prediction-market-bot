"""One unit of each exclusive outcome at synchronized minute closes."""

import csv
from collections import defaultdict
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path


def basket(quotes):
    if not quotes or not all(q and 0 < q[0] < q[1] < 1 for q in quotes):
        return None
    for side in ("yes","no"):
        cost = D(0)
        for b,a in quotes:
            p = D(str(a)) if side=="yes" else 1-D(str(b))
            cost += p + (D(".07")*p*(1-p)).quantize(D(".0001"),ROUND_CEILING)
        profit = (1 if side=="yes" else len(quotes)-1)-cost
        if profit > 0:
            return side,float(profit)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]/"reports"
    for file,delimiter,n in [("slow/quotes.csv",",",3),("weather/markets.tsv","\t",6)]:
        events = defaultdict(list)
        with (root/file).open() as f:
            for r in csv.DictReader(f,delimiter=delimiter):
                if r.get("day","9999") < "2026-05-28" or r.get("quote_time",r["decision"]) != r["decision"]:
                    continue
                if r["bid"] and r["ask"] and 0<float(r["bid"])<float(r["ask"])<1:
                    events[r["ticker"].rsplit("-",1)[0]].append((float(r["bid"]),float(r["ask"])))
        complete = [qs for qs in events.values() if len(qs)==n]
        print(file,len(complete),"complete",sum(bool(basket(qs)) for qs in complete),"positive")
