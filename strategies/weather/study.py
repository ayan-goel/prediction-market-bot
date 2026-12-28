"""Walk-forward estimation, price-only scenarios and a separate trade-print screen."""

from collections import defaultdict
from dataclasses import dataclass
from statistics import fmean

from edge.rounds import sign_test
from weather.pricing import (
    CLIP,
    FROZEN,
    Event,
    Forecast,
    Fit,
    Sample,
    blend,
    choose,
    estimate,
    follows,
    market_probs,
)

SOURCES = ("gfs_global", "gfs_hrrr", "gfs_mos", "nbm", "nws_point")
MODELS = (*SOURCES, "pool", "blend")
METHODS = ("quote", "print", "depth")
THRESHOLDS = (0.05, 0.10)
FAMILY = len(MODELS) * len(METHODS) * len(THRESHOLDS)


@dataclass(frozen=True)
class Prediction:
    event: Event
    source: str
    forecast: Forecast
    fit: Fit
    probabilities: list[float]


def forecasts_for(event, inputs):
    available = {
        k: v
        for k, v in inputs.items()
        if k in SOURCES and 0 < v.issued <= v.available < event.decision
    }
    if len(available) >= 2:
        available["pool"] = Forecast(
            fmean(f.high for f in available.values()),
            max(f.issued for f in available.values()),
            max(f.available for f in available.values()),
        )
    return available


def predict(events, inputs):
    history = defaultdict(list)
    for e in sorted(events, key=lambda ev: (ev.decision, ev.series)):
        market = market_probs(e.bins)
        for name, fc in forecasts_for(e, inputs.get((e.series, e.day), {})).items():
            past = history[(e.series, name)]
            prediction = estimate(e, fc, past)
            if prediction:
                p, params = prediction
                yield Prediction(e, name, fc, params, p)
                if name == "pool" and market:
                    yield Prediction(e, "blend", fc, params, blend(p, market))
            # The fit also checks each publication time. Sorting by event date alone
            # would let delayed outcomes leak into the next day's calibration.
            if e.decision < FROZEN:
                past.append(Sample(e.settlement, e.actual - fc.high))


def evaluate(pred, volume, complete):
    e = pred.event
    order = choose(e, pred.probabilities)
    if not order:
        return
    leg = e.bins[order.i]
    in_bin = (leg.low is None or e.actual >= leg.low) and (
        leg.high is None or e.actual <= leg.high
    )
    won = in_bin == (order.side == "yes")
    key = (e.series, str(e.day))
    qty = (
        volume.get((leg.ticker, order.side, order.price), 0)
        if key in complete
        else None
    )
    price_ok = follows(e, order)
    capital = CLIP * order.price + order.fees
    # A public trade cannot establish resting size or queue priority. Never promote
    # the print-conditioned scenario to a depth observation.
    return dict(
        day=str(e.day),
        series=e.series,
        period="train" if e.decision < FROZEN else "holdout",
        model=pred.source,
        ticker=leg.ticker,
        side=order.side,
        decision=e.decision,
        entry=e.decision + 60,
        settlement=e.settlement,
        probability=order.probability,
        price=order.price,
        fees=order.fees,
        edge=order.edge,
        spread=leg.ask - leg.bid,
        volume=qty,
        price_ok=price_ok,
        print_ok=price_ok and qty is not None and qty >= CLIP,
        won=won,
        capital=capital,
        pnl=CLIP * int(won) - capital,
    )


def summarize(orders, source, threshold, method, period, family=FAMILY):
    selected = [
        r
        for r in orders
        if r["model"] == source
        and r["period"] == period
        and r["edge"] + 1e-10 >= threshold
    ]
    result = dict(
        period=period,
        model=source,
        threshold=threshold,
        method=method,
        signals=len(selected),
        coverage=sum(r["volume"] is not None for r in selected),
    )
    if method == "depth" and not any("depth_ok" in r for r in selected):
        # The study contains no verifiable resting book history. Unknown execution is
        # distinct from a documented attempt with no fills.
        return dict(result, status="unavailable", **{"pass": False})
    if method not in METHODS:
        raise ValueError("bad evidence type")
    field = {"quote": "price_ok", "print": "print_ok", "depth": "depth_ok"}[method]
    rows = [r for r in selected if r.get(field) is True]
    daily = defaultdict(float)
    flows = defaultdict(float)
    settlements = defaultdict(float)
    for r in rows:
        daily[r["day"]] += r["pnl"] - 0.01 * CLIP
        flows[r["entry"]] += r["capital"]
        flows[r["settlement"]] -= r["capital"]
        settlements[r["settlement"]] += r["pnl"]
    peak = active = high = balance = draw = 0.0
    for t in sorted(flows):
        active += flows[t]
        peak = max(peak, active)
        balance += settlements[t]
        high = max(high, balance)
        draw = max(draw, high - balance)
    n = len(rows)
    hours = sum((r["settlement"] - r["entry"]) * r["capital"] / 3600 for r in rows)
    stress = sum(daily.values())
    # Treat all cities on the same target date as one observation. Repeat selection
    # penalties even for absent sources so a missing archive cannot relax the gate.
    raw = sign_test(list(daily.values()), 1) if n else None
    result.update(
        status={
            "quote": "indicative",
            "print": "print_proxy",
            "depth": "observed_depth",
        }[method],
        trades=n,
        days=len(daily),
        cities=len({r["series"] for r in rows}),
        fees=sum(r["fees"] for r in rows),
        mean_edge=fmean(r["edge"] for r in rows) if n else None,
        mean_spread=fmean(r["spread"] for r in rows) if n else None,
        hit=fmean(r["won"] for r in rows) if n else None,
        net=balance,
        drawdown=draw,
        peak=peak,
        dollar_hours=hours,
        roc=balance / peak if peak else None,
        annual=8760 * balance / hours if hours else None,
        stress=stress,
        stress_without_best=stress - max(daily.values(), default=0),
        p=raw,
        adjusted_p=min(1.0, raw * family) if raw is not None else None,
    )
    result["pass"] = False
    return result


def gate(train, test):
    # INVARIANT: neither candles nor prints verify executable size. Live paper
    # confirmation requires actual depth and all precommitted checks on one rule.
    if any(
        row["method"] != "depth" or row["status"] != "observed_depth"
        for row in (train, test)
    ):
        return False
    return (
        train["net"] > 0
        and test["net"] > 0
        and test["trades"] >= 30
        and test["days"] >= 15
        and test["cities"] >= 3
        and test["stress"] > 0
        and test["stress_without_best"] > 0
        and test["adjusted_p"] is not None
        and test["adjusted_p"] < 0.05
    )


def ledger(orders):
    for name in MODELS:
        for threshold in THRESHOLDS:
            for method in METHODS:
                train, test = [
                    summarize(orders, name, threshold, method, period)
                    for period in ("train", "holdout")
                ]
                test["pass"] = gate(train, test)
                yield train
                yield test
