"""Frozen daily-high probability and order-selection rules. No exchange I/O."""

from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_CEILING
from math import isfinite
from statistics import NormalDist, fmean, stdev

FROZEN = int(datetime(2026, 7, 1, tzinfo=timezone.utc).timestamp())
CLIP = 5


@dataclass(frozen=True)
class Bin:
    ticker: str
    low: int | None
    high: int | None
    bid: float | None
    ask: float | None
    next_bid: float | None
    next_ask: float | None
    rate: float


@dataclass(frozen=True)
class Event:
    series: str
    day: date
    decision: int
    settlement: int
    actual: int
    bins: tuple[Bin, ...]


@dataclass(frozen=True)
class Forecast:
    high: float
    issued: int
    available: int


@dataclass(frozen=True)
class Sample:
    settlement: int
    error: float


@dataclass(frozen=True)
class Fit:
    n: int
    bias: float
    sd: float


@dataclass(frozen=True)
class Order:
    i: int
    side: str
    price: float
    fees: float
    probability: float
    edge: float


def fee(p, rate, day):
    price = Decimal(str(p))
    raw = Decimal(str(rate)) * CLIP * price * (1 - price)
    # Direct-member centicent balances were documented May 28. Use the older
    # cent ceiling before then. Debit includes price and fees at cash precision.
    step = Decimal(".01" if day < date(2026, 5, 28) else ".0001")
    cost = price * CLIP
    model = raw.quantize(Decimal(".000001"), rounding=ROUND_CEILING)
    return float((model + cost).quantize(step, rounding=ROUND_CEILING) - cost)


def fit(history, decision):
    # INVARIANT: never use pending outcomes, even if their target date is yesterday.
    # Freeze before July, including for the last holdout day. Twenty data points keep
    # individual errors from dominating the scale. The floor limits overconfidence.
    errors = [x.error for x in history if x.settlement < min(decision, FROZEN)]
    if len(errors) < 20:
        return None
    return Fit(len(errors), fmean(errors), max(1.0, stdev(errors)))


def distribution(bins, dist):
    # The NWS observation is an integer. Shift inclusive bounds by half a degree
    # to partition the continuous forecast error without overlap.
    return [
        (1 if b.high is None else dist.cdf(b.high + 0.5))
        - (0 if b.low is None else dist.cdf(b.low - 0.5))
        for b in bins
    ]


def estimate(event, forecast, history):
    if not (
        0 < forecast.issued <= forecast.available < event.decision
        and isfinite(forecast.high)
    ):
        return None
    fitted = fit(history, event.decision)
    if not fitted:
        return None
    return distribution(
        event.bins, NormalDist(forecast.high + fitted.bias, fitted.sd)
    ), fitted


def two_sided(bid, ask):
    return bid is not None and ask is not None and 0 < bid < ask < 1


def market_probs(bins):
    # This stricter requirement applies to any model that consumes the whole book.
    # A missing side is not evidence for an endpoint probability.
    if not all(two_sided(b.bid, b.ask) for b in bins):
        return None
    mids = [(b.bid + b.ask) / 2 for b in bins]
    return [v / sum(mids) for v in mids]


def blend(model, market):
    return [(p + m) / 2 for p, m in zip(model, market, strict=True)]


def choose(event, probabilities):
    best = None
    for i, (b, p) in enumerate(zip(event.bins, probabilities, strict=True)):
        if not two_sided(b.bid, b.ask):
            continue
        for side, price, prob in (
            ("yes", b.ask, p),
            ("no", round(1 - b.bid, 6), 1 - p),
        ):
            charge = fee(price, b.rate, event.day)
            order = Order(i, side, price, charge, prob, prob - price - charge / CLIP)
            # Deterministic tie break in ascending temperature order, then YES.
            if best is None or order.edge > best.edge + 1e-10:
                best = order
    return best


def follows(event, order):
    b = event.bins[order.i]
    if not two_sided(b.next_bid, b.next_ask):
        return False
    price = b.next_ask if order.side == "yes" else 1 - b.next_bid
    return price <= order.price + 1e-10
