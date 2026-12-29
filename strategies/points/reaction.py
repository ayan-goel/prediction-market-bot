"""Running totals on the public play clock. No settlement fields enter this module."""

from collections import defaultdict
from datetime import datetime
from decimal import Decimal as D, ROUND_CEILING
from math import ceil
import re
from typing import NamedTuple
from unicodedata import normalize


class Play(NamedTuple):
    seq: int
    ts: float
    away: int
    home: int
    away_team: int
    scoring_team: int | None
    score: bool
    value: int
    player_id: int | None
    name: str | None


def norm(name):
    return re.sub("[^a-z]", "", normalize("NFKD",name).lower())


def contract(m,day,key):
    if (m["event_ticker"]!=key or m["market_type"]!="binary" or m["strike_type"]!="greater"
            or not m["ticker"].startswith(key+"-")):
        return None
    rule = re.fullmatch(
        r"If (.+?) records (\d+)\+ points in the .+? vs .+? Pro Basketball game originally scheduled for "
        + day.strftime("%b %-d, %Y") + r", then the market resolves to Yes\.", m["rules_primary"])
    if rule:
        level=int(rule[2])
        if m.get("floor_strike")==level-.5 and m["ticker"].endswith("-"+str(level)):
            return norm(rule[1]),level
    return None


def opportunities(plays,contracts):
    pending,observed,ready={},{},{}
    identities={}
    totals=defaultdict(int)
    away=home=prev=0
    # Stop on any anomalous scoring play or clock. Keep earlier decisions only if
    # their cutoff has already passed. Never filter on the final box score.
    for seq,p in enumerate(plays,1):
        if p.seq!=seq:
            return ready
        # Substitutions and other annotations can arrive out of clock order.
        # They neither add points nor provide confirmation.
        if not p.score:
            continue
        if p.ts>=prev:
            ready.update((k,v) for k,v in observed.items() if v[1]<p.ts)
        if p.ts<prev:
            return ready
        change=(p.away-away,p.home-home)
        value=p.value
        if change!=((value,0) if p.scoring_team==p.away_team else (0,value)):
            return ready
        if p.score:
            if value not in (1,2,3) or not p.name or not p.player_id or not p.scoring_team:
                return ready
            name=norm(p.name)
            if name in identities and identities[name]!=p.player_id:
                return ready
            identities[name]=p.player_id
            totals[p.player_id]+=value
        # Require another score-consistent update within the latency buffer.
        for k,v in pending.items():
            if v[0]<p.ts<=v[1]:
                observed[k]=v
        if p.score:
            for (player,level),(ticker,opened) in contracts.items():
                if player==name and totals[p.player_id]-value < level+2 <= totals[p.player_id]:
                    if opened <= p.ts:
                        pending[ticker]=(p.ts,60*ceil((p.ts+120)/60))
        prev,away,home=p.ts,p.away,p.home
    return observed


def offer(candles,when):
    bars=[r for r in candles if r["end_period_ts"]==when]
    if len(bars)>1:
        raise ValueError("duplicate minute")
    if bars:
        a=(bars[0].get("yes_ask") or {}).get("close_dollars")
        b=(bars[0].get("yes_bid") or {}).get("close_dollars")
        if a and 0<D(a)<1 and (not b or 0<=D(b)<D(a)):
            return D(a)
    return None


def fee(p):
    return (D(".07")*p*(1-p)).quantize(D(".0001"),ROUND_CEILING)


def printed(trades,ticker,check,limit):
    return any(
        r["ticker"]==ticker and r["is_block_trade"] is False
        and r["taker_outcome_side"]=="yes" and r["taker_book_side"]=="bid"
        and check < datetime.fromisoformat(r["created_time"]).timestamp() <= check+60
        and 0<D(r["yes_price_dollars"])<=limit and D(r["count_fp"])>=1
        for r in trades
    )
