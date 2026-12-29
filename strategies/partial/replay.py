"""One decision per event, with a separate paired-book diagnostic."""

from decimal import Decimal as D, ROUND_CEILING
from statistics import NormalDist

from partial.sources import DAILY,WEEKLY,stamp


def chance(inputs,series,cut):
    step=.0001 if series in (DAILY,WEEKLY) else 1
    return 1-NormalDist(inputs["mean"],inputs["sigma"]).cdf(float(cut)+step/2)


def taker(p):
    return (D(".07")*p*(1-p)).quantize(D(".0001"),ROUND_CEILING)


def quote(bars,at,age=300):
    past=[r for r in bars if at-age<=r["end_period_ts"]<=at]
    if not past:
        return None
    # A stale two-sided close may not replace a newer invalid book.
    bar=max(past,key=lambda b:b["end_period_ts"])
    b,a=[(bar.get(k) or {}).get("close_dollars") for k in ("yes_bid","yes_ask")]
    if b and a and 0<D(b)<D(a)<1:
        return bar["end_period_ts"],D(b),D(a)


def order(r,side):
    p=r["ask"] if side=="yes" else 1-r["bid"]
    return dict(ticker=r["ticker"],side=side,price=p,fee=taker(p))


def best(options,minimum):
    good=[(edge,legs) for edge,legs in options if edge>=minimum]
    if good:
        return min(good,key=lambda row:(-row[0],[leg["ticker"] for leg in row[1]]))[1]
    return []


def pick(rows):
    options=[]
    for row in rows:
        p=D(str(row["p"]))
        for side,chance in (("yes",p),("no",1-p)):
            leg=order(row,side)
            options.append((chance-leg["price"]-leg["fee"],[leg]))
    return best(options,D(".05"))


def pair(daily,weekly):
    # YES at the lower threshold and NO at the higher pay at least $1
    # if both use the same AAA observation. Never assume an atomic fill.
    options=[]
    for pool,other in ((daily,weekly),(weekly,daily)):
        for low in pool:
            for high in other:
                if low["cut"]<=high["cut"]:
                    legs=[order(low,"yes"),order(high,"no")]
                    options.append((1-sum(r["price"]+r["fee"] for r in legs),legs))
    return best(options,D(".03"))


def print_support(trade,order,check):
    side=order["side"]
    return (trade["ticker"]==order["ticker"] and trade["is_block_trade"] is False
            and trade["taker_outcome_side"]==side and trade["taker_book_side"]=={"yes":"bid","no":"ask"}[side]
            and check<stamp(trade["created_time"])<=check+300
            and D(trade["count_fp"])>=1 and 0<D(trade[side+"_price_dollars"])<=order["price"])


def printed(archive,leg,check):
    cursor=""
    for i in range(10):
        t=leg["ticker"]
        data=archive.get(f"trades/{t}-{i}","/markets/trades",ticker=t,min_ts=check,
                         max_ts=check+301,limit=1000,cursor=cursor)
        if any(print_support(r,leg,check) for r in data["trades"]):
            return True
        cursor=data["cursor"]
        if not cursor:
            return False
    raise ValueError("trade pagination incomplete")


def score(archive,legs,rows,bars,at):
    by_id={r["ticker"]:r for r in rows}
    for leg in legs:
        k=leg["ticker"]
        later=quote(bars[k],at+60,0)
        price=(later[2] if leg["side"]=="yes" else 1-later[1]) if later else None
        retained=price is not None and price<=leg["price"]
        winner=by_id[k]["yes"]==int(leg["side"]=="yes")
        leg.update(later=price,retained=retained,supported=retained and printed(archive,leg,at+60),
                   net=int(winner)-leg["price"]-leg["fee"])
    return legs
