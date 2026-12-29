"""One-unit passive paper quotes backed only by public books and public prints."""

from decimal import Decimal, ROUND_CEILING
import random
import time
from urllib.parse import urlencode

from forward import deadline, live
from forward.feeds import ERRORS, eligible
from longshots.passive import side
from rewards.pool import estimate
from slow.replay import execute, prices, tape

D = Decimal


def proposal(first, arrival, trades):
    if not first or not arrival or not 5 <= arrival["received"]-first["received"] <= 90:
        return None
    if any(first[k] != arrival[k] for k in ("bid","ask")):
        return None
    bid,ask = arrival["bid"],arrival["ask"]
    if not .02 <= round(ask-bid,4) <= .15 or len(trades)>10 or sum(t[3] for t in trades)>100:
        return None
    # Reserve the larger visible queue at either observation. Never infer
    # that a canceled order ahead of us improved priority.
    return dict(bid=bid,ask=ask,longshot=side(bid,ask),
                bid_queue=max(first["bid_size"],arrival["bid_size"]),
                ask_queue=max(first["ask_size"],arrival["ask_size"]))


def review(d, trades):
    return {k:execute(trades,round(d[k]*100),taker,D(str(d[k+"_queue"])))
            for k,taker in (("bid","no"),("ask","yes"))}


def survival(d, at, fills, candles):
    # These shadow policies only shorten the fixed order's lifetime. Queue
    # position never improves and a canceled quote is never reposted.
    first = (int(at)//60+1)*60
    changes = gaps = 3600
    bars = {c["end_period_ts"]:c for c in candles}
    for ts in range(first, int(at)+1+3600, 60):
        bar = bars.get(ts)
        if not bar:
            gaps = min(gaps, ts-at)
            continue
        mark = prices([bar],ts)
        if not mark or mark[:2] != (d["bid"],d["ask"]):
            changes = ts-at
            break
    stops = {"five_minute":300, "change":changes, "cancel":min(changes,gaps)}
    return {name:{side:age if age and age<limit else None for side,age in fills.items()}
            for name,limit in stops.items()}


def cash(d, fills, outcome, rate):
    net = D(0)
    for k,sign in (("bid",1),("ask",-1)):
        if fills[k] is not None:
            p = D(str(d[k]))
            charge = (D(str(rate))*p*(1-p)).quantize(D(".0001"),ROUND_CEILING)
            net += sign*(outcome-p)-charge
    return float(net)


def prints(ticker, at, window):
    start,end = (at-3600,at) if window=="prior" else (at,at+3600)
    cursor = ""
    def read(_):
        nonlocal cursor
        args = dict(ticker=ticker,limit=1000,min_ts=int(start)-1,max_ts=int(end)+2)
        if cursor:
            args["cursor"] = cursor
        response,_ = live.get(live.API+"/markets/trades?"+urlencode(args))
        cursor = response["cursor"]
        return response
    return [x for x in tape(read,ticker,at) if start-at < x[0] <= end-at]


def market(ticker):
    m = live.get(f"{live.API}/markets/{ticker}")[0]["market"]
    if m["ticker"] != ticker:
        raise ValueError("market identity")
    return m


def terms(m):
    event = m["event_ticker"]
    series = event.split("-")[0]
    info = live.get(f"{live.API}/series/{series}")[0]["series"]
    e = live.get(f"{live.API}/events/{event}")[0]["event"]
    if e["event_ticker"] != event or e["series_ticker"] != info["ticker"] or info["ticker"] != series:
        raise ValueError("fee scope")
    kind = e.get("fee_type_override") or info["fee_type"]
    multiplier = e.get("fee_multiplier_override")
    if multiplier is None:
        multiplier = info["fee_multiplier"]
    if kind not in ("quadratic","quadratic_with_maker_fees") or multiplier != 1:
        raise ValueError("fee schedule")
    return .0175 if kind=="quadratic_with_maker_fees" else 0


def finish(journal, row, old):
    d,at = row["data"],row["recorded"]
    ticker = d["ticker"]
    if time.time() < at+4000:
        return
    if old is None:
        trades = prints(ticker,at,"later")
        fills = review(d,trades)
        moves = {}
        bars = []
        if any(fills.values()):
            series = ticker.split("-")[0]
            url = f"{live.API}/series/{series}/markets/{ticker}/candlesticks"
            candles = live.get(f"{url}?start_ts={int(at)}&end_ts={int(at)+3960}&period_interval=1")[0]
            bars = candles["candlesticks"]
            for k,age in fills.items():
                if age is not None:
                    q = prices(candles["candlesticks"],at+age+300,120)
                    if q:
                        moves[k] = (1 if k=="bid" else -1)*(q[0]+q[1]-d["bid"]-d["ask"])/2
        # Preserve all qualifying-window prints for a later independent replay.
        old = dict(ticker=ticker,fills=fills,moves=moves,policies=survival(d,at,fills,bars),
                   prints=[[t,s,str(p),str(v)] for t,s,p,v in trades])
        journal.append("maker_check",old)
    if not any(old["fills"].values()):
        return
    m = market(ticker)
    y = live.payout(ticker,m,at,time.time())
    if y is not None:
        journal.append("maker_settle",dict(ticker=ticker,outcome=y,settled=m["settlement_ts"],
                       net=cash(d,old["fills"],y,d["rate"])))


def opportunities(now):
    listings,_ = live.get(live.API+"/markets?series_ticker=KXNCAAMBGAME&status=open&limit=1000")
    # Kalshi's scheduled close can be days after tipoff. Restrict entries to
    # tomorrow or later and cross-check with the announced game time.
    from college.hoops import games, slate, NY
    from datetime import datetime, timedelta
    starts = {}
    for i in (1,2):
        day = datetime.fromtimestamp(now,NY).date()+timedelta(days=i)
        for g in games(live.get(slate(day))[0]):
            if g["small"] and g["start"] > now+7200:
                starts[g["ticker"]] = g["start"]
    items = [m for m in listings["markets"] if m["ticker"] in starts and eligible(m,now)
             and round(float(m["yes_ask_dollars"])-float(m["yes_bid_dollars"]),4)>=.02]
    rng = random.Random(int(now//1800))
    rng.shuffle(items)
    for m in items[:8]:
        yield m,None
    programs,_ = live.get(live.API+"/incentive_programs?status=active&type=liquidity&limit=10000")
    pools = [p for p in programs["incentive_programs"] if live.stamp(p["end_date"])>now+4000]
    for p in rng.sample(pools,min(14,len(pools))):
        yield market(p["market_ticker"]),p


def run(journal):
    rows = journal.rows
    opened = {r["data"]["ticker"]:r for r in rows if r["kind"]=="maker_open"}
    checked = {r["data"]["ticker"]:r["data"] for r in rows if r["kind"]=="maker_check"}
    done = {r["data"]["ticker"] for r in rows if r["kind"]=="maker_settle"}
    busy = {t for t in opened if t not in done and
            (t not in checked or any(checked[t]["fills"].values()))}
    for t in sorted(busy):
        try:
            finish(journal,opened[t],checked.get(t))
        except ERRORS as exc:
            print("maker check",t,type(exc).__name__,flush=True)
    # Reserve one dollar per pair until expiry or settlement. Even if both
    # sides fill, the combined entry cost including fees cannot exceed $1.
    capacity = min(6, 50-len(busy))
    if capacity <= 0:
        return
    candidates = []
    events = {r["data"]["event"] for r in opened.values()}
    for m,p in opportunities(time.time()):
        t = m["ticker"]
        if (m["event_ticker"] in events or m["price_level_structure"]!="linear_cent"
                or not eligible(m,time.time()) or live.stamp(m["close_time"]) >= deadline.STOP):
            continue
        try:
            rate = terms(m)
            response,at = live.get(f"{live.API}/markets/{t}/orderbook?depth=0",live_book=True)
            book = response["orderbook_fp"]
            first = live.book(book)
            if not first:
                continue
            first["received"] = at
            if p:
                scenarios = {str(n):estimate(m,book,p,n,at) for n in (1,10,50,100)}
                journal.append("reward_snapshot",dict(ticker=t,program=p["id"],at=at,
                               first=first,scenarios=scenarios))
            prior = prints(t,at,"prior")
            if len(prior)>10 or sum(x[3] for x in prior)>100:
                continue
            candidates.append((m,first,rate,prior))
            events.add(m["event_ticker"])
            if len(candidates)>=capacity:
                break
        except ERRORS as exc:
            print("maker candidate",t,type(exc).__name__,flush=True)
    for m,first,rate,prior in candidates:
        t = m["ticker"]
        time.sleep(max(0,first["received"]+5.1-time.time()))
        try:
            arrival = live.depth(t)
            plan = proposal(first,arrival,prior)
        except ERRORS:
            continue
        if plan:
            journal.append("maker_open",dict(plan,ticker=t,event=m["event_ticker"],rate=rate,
                           first=first,arrival=arrival,prior_trades=len(prior),
                           prior_volume=float(sum(r[3] for r in prior))))
