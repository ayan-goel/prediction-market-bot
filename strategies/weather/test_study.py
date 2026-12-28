from datetime import date, timedelta
from dataclasses import replace
from weather.forecasts import clock, SITES
from weather.pricing import Forecast, Event, Bin
from weather.study import forecasts_for, predict, evaluate, summarize
import pytest


def fake(day, actual=72):
    t = clock(day, SITES["KXHIGHNY"])[1]
    bins = tuple(
        Bin(f"{day}_{i}", lo, hi, 0.1, 0.15, 0.1, 0.14, 0.07)
        for i, (lo, hi) in enumerate(
            [(None, 69), (70, 71), (72, 73), (74, 75), (76, 77), (78, None)]
        )
    )
    return Event("KXHIGHNY", day, t, t + 86400, actual, bins)


def panel():
    events = [fake(date(2026, 5, 1) + timedelta(days=i)) for i in range(92)]
    inputs = {
        (e.series, e.day): {
            "gfs_global": Forecast(70, e.decision - 7200, e.decision - 3600),
            "nbm": Forecast(72, e.decision - 18000, e.decision - 12000),
        }
        for e in events
    }
    return events, inputs


def test_ensemble_honors_availability():
    ev, x = panel()
    e = ev[0]
    values = x[(e.series, e.day)]
    assert forecasts_for(e, values)["pool"].high == 71
    assert "pool" not in forecasts_for(
        e, dict(values, nbm=Forecast(75, 1, e.decision + 1))
    )


def test_blind_july_and_prequential():
    ev, x = panel()
    a = list(predict(ev, x))
    b = list(predict([replace(e, actual=78) if e.day.month == 7 else e for e in ev], x))
    assert len(a) == len(b)
    assert min(p.event.day for p in a) == date(2026, 5, 22)
    assert {p.fit.n for p in a if p.event.day.month == 7} == {60}
    assert [p.probabilities for p in a] == [p.probabilities for p in b]
    assert all(abs(sum(p.probabilities) - 1) < 1e-9 for p in a)


def test_ledger_is_not_volume_as_depth():
    ev, x = panel()
    row = next(
        p for p in predict(ev, x) if p.source == "pool" and p.event.day.month == 7
    )
    order = evaluate(row, {}, set())
    assert order["price_ok"] and order["pnl"] > 0
    assert order["volume"] is None and not order["print_ok"]
    key = (row.event.series, str(row.event.day))
    same_price = {(order["ticker"], order["side"], round(order["price"], 6)): 5}
    yes = evaluate(row, same_price, {key})
    assert yes["print_ok"] and yes["price_ok"]
    report = summarize([yes], "pool", 0.05, "print", "holdout", 42)
    assert report["trades"] == 1 and not report["pass"] and report["hit"] == 1
    assert report["net"] == pytest.approx(5 * (1 - yes["price"]) - yes["fees"])


def test_one_losing_day_can_reverse_a_gain():
    ev, x = panel()
    chosen = next(
        p for p in predict(ev, x) if p.source == "pool" and p.event.day.month == 7
    )
    a = evaluate(chosen, {}, set())
    b = dict(
        a,
        day="2026-07-02",
        pnl=-2,
        entry=a["entry"] + 86400,
        settlement=a["settlement"] + 86400,
    )
    report = summarize([a, b], "pool", 0.05, "quote", "holdout", 42)
    assert report["drawdown"] == 2 and report["stress_without_best"] < 0
    assert report["days"] == 2 and report["adjusted_p"] == 1


def test_gate_requires_joint_performance_and_documented_size():
    from weather.study import gate

    a = dict(
        net=3.0,
        stress=2.0,
        stress_without_best=1.0,
        adjusted_p=0.002,
        days=22,
        trades=49,
        cities=4,
        method="depth",
        status="observed_depth",
    )
    assert gate(a, a)
    assert not gate(a, dict(a, method="print"))
    assert not gate(a, dict(a, status="unavailable"))
    for key, value in (
        ("trades", 29),
        ("days", 14),
        ("cities", 2),
        ("stress_without_best", 0),
        ("adjusted_p", 0.05),
    ):
        assert not gate(a, dict(a, **{key: value}))
    assert not gate(dict(a, net=-1), a)
