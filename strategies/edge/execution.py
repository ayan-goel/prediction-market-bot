"""Common inventory, fee and cash-flow accounting for the sweep."""

from typing import NamedTuple
from collections import defaultdict
import math

UNIT = 1_000_000
DAY = 86_400 * UNIT


class Tick(NamedTuple):
    us: int
    index: int
    generation: int
    bid: int
    ask: int
    bq: int
    aq: int
    buy: int
    sell: int
    bid250: int
    ask250: int
    bq250: int
    aq250: int
    bid1000: int
    ask1000: int
    bq1000: int
    aq1000: int
    maker_yes: int
    maker_no: int


class Spec(NamedTuple):
    key: str
    cluster: str
    category: str
    expiry: int
    taker: float
    maker: float
    minimum: float


class Trade(NamedTuple):
    strategy: str
    cluster: str
    key: str
    side: int
    qty: float
    price: float
    fee: float
    entry: int
    end: int
    pnl: float | None
    exit_fee: float

    @property
    def locked(self):
        return self.qty * self.price + self.fee


def cost(spec, p, q, maker, sell=False):
    rate = spec.maker if maker else spec.taker
    if rate is None or rate < 0:
        raise ValueError("unknown fee")
    model = rate * q * p * (1 - p)
    if spec.key.startswith("P:"):
        return math.floor(model * 1e5 + 0.5 + 1e-9) / 1e5
    # Kalshi direct membership. Accumulated partial-fill rounding refunds are omitted.
    revenue = (1 if sell else -1) * p * q
    fee = math.ceil(model * 1e6 - 1e-9) / 1e6
    return max(0.0, revenue - math.floor((revenue - fee) * 1e4 + 1e-8) / 1e4)


def order(t, spec, side, style):
    if spec.minimum > 5 or not t.bid or not t.bid250:
        return None
    buy = side == 1
    if style == "take":
        # Price-protected IOC. A better price at arrival is allowed, a worse one cancels.
        price = t.ask250 if buy else UNIT - t.bid250
        if (t.aq250 if buy else t.bq250) < 5 * UNIT or price > (
            t.ask if buy else UNIT - t.bid
        ):
            return None
        qty = 5
    elif style == "make":
        price = t.bid if buy else UNIT - t.ask
        qty = (t.maker_yes if buy else t.maker_no) / UNIT
        if qty <= 0:
            return None
    else:
        raise ValueError("unknown execution style")
    return price / UNIT, qty, cost(spec, price / UNIT, qty, style == "make")


def exit_price(t, side, qty):
    if not t.bid250 or (t.bq250 if side == 1 else t.aq250) + 1e-6 < qty * UNIT:
        return None
    return (t.bid250 if side == 1 else UNIT - t.ask250) / UNIT


def settle_trade(trade, spec, at, p, settled=False):
    fee = 0 if settled else cost(spec, p, trade.qty, False, True)
    return trade._replace(end=at, pnl=trade.qty * p - trade.locked - fee, exit_fee=fee)


def stats(rows, cutoff):
    # Sum simultaneous releases before new commitments. Unpriced positions remain locked
    # until cutoff. They count at full loss only in the separate downside bound.
    cash = defaultdict(float)
    marks = defaultdict(float)
    groups = defaultdict(float)
    n = hit = missing = 0
    open_capital = fees = volume = dollar_days = stress = 0.0
    for r in rows:
        if r.entry > cutoff:
            raise ValueError("entry after cutoff")
        end = r.end or cutoff
        if end < r.entry:
            raise ValueError("negative holding time")
        cash[r.entry] += r.locked
        cash[end] -= r.locked
        dollar_days += r.locked * (end - r.entry) / DAY
        volume += r.qty
        fees += r.fee + r.exit_fee
        groups[r.cluster] -= 0.01 * r.qty
        if r.pnl is None:
            missing += 1
            open_capital += r.locked
            groups[r.cluster] -= r.locked
        else:
            n += 1
            hit += r.pnl > 1e-9
            marks[end] += r.pnl
            groups[r.cluster] += r.pnl
    peak = active = balance = high = draw = 0.0
    for t in sorted(cash):
        active += cash[t]
        peak = max(peak, active)
        balance += marks.get(t, 0.0)
        high = max(high, balance)
        draw = max(draw, high - balance)
    floor = balance - open_capital
    stress = sum(groups.values())
    return dict(
        trades=n + missing,
        closed=n,
        unresolved=missing,
        units=volume,
        fees=fees,
        net=balance,
        floor=floor,
        hit=hit / n if n else None,
        drawdown=draw,
        peak=peak,
        dollar_days=dollar_days,
        roc=balance / peak if peak > 0 else None,
        annual=365 * balance / dollar_days if dollar_days > 0 else None,
        clusters=len(groups),
        stress=stress,
        leave_one_out=stress - max(groups.values(), default=0),
        by_event=dict(groups),
    )
