"""EPL one-hour passive replay. Closing odds are diagnostics only."""

import csv
from datetime import datetime
from decimal import Decimal, ROUND_CEILING
import json
from pathlib import Path
from statistics import mean
import sys
from longshots.passive import side


def timestamp(s):
    return datetime.fromisoformat(s).timestamp()


def maker_fee(cents):
    p = Decimal(cents)/100
    return float((Decimal(".0175")*p*(1-p)).quantize(Decimal(".0001"), ROUND_CEILING))


def execute(trades, limit, taker, ahead):
    # No credit for cancellations. Prints at our price can only reduce the
    # queue. Require a full unit strictly through the limit on a later trade.
    for age, side, price, qty in trades:
        if age < 5 or age > 3600 or side != taker:
            continue
        through = (price-limit) * (1 if taker == "yes" else -1)
        if through < 0:
            continue
        if through > 0 and qty >= ahead+1:
            return age
        ahead = max(0,ahead-qty)


def prices(candles, t, age=300):
    recent = [c for c in candles if t-age <= c["end_period_ts"] <= t]
    if recent:
        c = max(recent,key=lambda r:r["end_period_ts"])
        b,a = (c[k].get("close_dollars") for k in ("yes_bid","yes_ask"))
        if b and a and 0 < float(b) < float(a) < 1:
            return float(b),float(a),c["end_period_ts"]


def tape(read,ticker,t):
    out = {}
    for page in range(20):
        data = read(f"{ticker}-{page}")
        for x in data["trades"]:
            if x["is_block_trade"]:
                continue
            side = x["taker_outcome_side"]
            price = Decimal(x["yes_price_dollars"])*100
            if (x["ticker"] != ticker or x["taker_book_side"] != {"yes":"bid","no":"ask"}[side]
                    or price+Decimal(x["no_price_dollars"])*100 != 100):
                raise ValueError("trade mismatch")
            row = (timestamp(x["created_time"])-t,side,price,Decimal(x["count_fp"]))
            if out.setdefault(x["trade_id"],row) != row:
                raise ValueError("conflicting trade")
        if not data["cursor"]:
            return sorted(out.values())
    raise ValueError("missing terminal page")


def replay(root,hours=None):
    def read(name):
        return json.loads((root/(name+".json")).read_bytes())

    info = read("series")["series"]
    changes = read("fees")["series_fee_change_arr"]
    if (info["fee_type"] != "quadratic_with_maker_fees" or info["fee_multiplier"] != 1
            or any(x["fee_multiplier"] != 1 or x["fee_type"] != info["fee_type"]
                   or timestamp(x["scheduled_ts"]) > timestamp("2026-11-01T00:00:00Z")
                   for x in changes)):
        raise ValueError("check fees")
    games = read("games")
    events = {e["event_ticker"]:e for i in range(0,500,50) if (root/f"events{i}.json").exists()
              for e in read(f"events{i}")["events"]}
    for g in games:
        college = "model" in g
        key,t = g["key"],g["start"]-(hours*3600 if hours else (86400 if college else 21600))
        event = events[key]
        ms = {m["ticker"]:m for m in event["markets"]}
        if (not event["mutually_exclusive"] or event.get("fee_type_override")
                or event.get("fee_multiplier_override") is not None or not set(g["tickers"])<=set(ms)):
            raise ValueError("event terms or teams")
        payload = read(key)
        bars = dict(zip(payload["market_tickers"],payload["market_candlesticks"],strict=True))
        for i,ticker in enumerate(g["tickers"]):
            m = ms[ticker]
            y = int(i == g["result"])
            if (m["status"]!="finalized" or m["result"]!=("yes" if y else "no")
                    or Decimal(m["settlement_value_dollars"])!=y
                    or not t+3600 < timestamp(m["close_time"]) <= timestamp(m["settlement_ts"])):
                raise ValueError(f"payout mismatch {ticker}")
            candles = bars[ticker]
            q = prices(candles,t)
            if q is None or timestamp(m["open_time"]) > t-3600:
                continue
            bid,ask,asof = q
            trades = tape(read,ticker,t)
            before = [v for dt,_,_,v in trades if -3600 < dt <= 0]
            late_bars = candles
            if college and not hours:
                last = read(key+"-close")
                late_bars = last["market_candlesticks"][last["market_tickers"].index(ticker)]
            late = prices(late_bars,g["start"]-60)
            row = dict(event=key,ticker=ticker,decision=t,quote_time=asof,bid=bid,ask=ask,
                       yes=y,prior_trades=len(before),prior_volume=float(sum(before)),
                       late_mid=mean(late[:2]) if late else None,
                       reference=g["benchmark"][i] if g["benchmark"] else None)
            row["model"] = g.get("model")
            row["slow"] = len(before)<=10 and sum(before)<=100 and round(ask-bid,4)>=.02
            for taker,limit,sgn,label in [("no",bid,1,"bid"),("yes",ask,-1,"ask")]:
                cents = round(limit*100)
                if abs(cents/100-limit)>1e-8:
                    raise ValueError("subcent market")
                row[label+"_longshot"] = side(bid,ask)==label
                for ahead in (0,10,100):
                    age = execute(trades,cents,taker,Decimal(ahead))
                    row[f"{label}_{ahead}"] = age
                    if ahead != 10:
                        continue
                    row[label+"_net"] = round(sgn*(y-limit)-maker_fee(cents),5) if age else None
                    row[label+"_fee"] = maker_fee(cents) if age else None
                    # Signed five-minute movement against the original midpoint,
                    # separate from spread capture. Never use a pre-fill mark.
                    mark = prices(candles,t+age+300,120) if age else None
                    row[label+"_move"] = round(sgn*(mean(mark[:2])-mean(q[:2])),5) if mark else None
            yield row


def describe(rows):
    slow = [r for r in rows if r["slow"]]
    print("markets, slow, events",len(rows),len(slow),len({r["event"] for r in slow}))
    for name, subset in [("slow",slow),("longshot",slow)]:
        sides = [(r,k) for r in subset for k in ("bid","ask")
                 if name=="slow" or r[k+"_longshot"]]
        for ahead in (0,10,100):
            fills = [(r,k) for r,k in sides if r[f"{k}_{ahead}"] is not None]
            print(name,len(sides),ahead,len(fills), round(sum(
                (1 if k=="bid" else -1)*(r["yes"]-r[k])-maker_fee(round(r[k]*100))
                for r,k in fills),4))
        moves = [r[k+"_move"] for r,k in sides if r[k+"_move"] is not None]
        print("moves",len(moves),mean(moves) if moves else None,
              "fees",sum(r[k+"_fee"] or 0 for r,k in sides))
    paired = [r for r in rows if r["reference"] and r["late_mid"]]
    for k in ["early","late_mid","reference"]:
        print(k,len(paired),mean(((r[k] if k!="early" else (r["ask"]+r["bid"])/2)
                                  -r["yes"])**2 for r in paired))


if __name__ == "__main__":
    windows = [int(h) for h in sys.argv[3:]] or [None]
    rows = [row for h in windows for row in replay(Path(sys.argv[1]),h)]
    with Path(sys.argv[2]).open("w") as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    describe(rows)
