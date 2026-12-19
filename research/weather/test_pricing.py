from dataclasses import replace
from datetime import date
from statistics import NormalDist
import pytest

from weather.pricing import (
    FROZEN,
    Bin,
    Event,
    Forecast,
    Sample,
    blend,
    choose,
    distribution,
    estimate,
    fit,
    fee,
    follows,
    market_probs,
)


def event():
    bins = tuple(
        Bin(str(i), lo, hi, 0.1, 0.15, 0.1, 0.14, 0.07)
        for i, (lo, hi) in enumerate(
            [(None, 69), (70, 71), (72, 73), (74, 75), (76, 77), (78, None)]
        )
    )
    return Event(
        "KXHIGHNY", date(2026, 7, 10), FROZEN + 800000, FROZEN + 900000, 72, bins
    )


def test_mass_at_integer_boundaries():
    d = NormalDist(72, 2)
    p = distribution(event().bins, d)
    assert sum(p) == pytest.approx(1)
    assert p[0] == pytest.approx(d.cdf(69.5))
    assert p[2] == pytest.approx(d.cdf(73.5) - d.cdf(71.5))
    assert p[-1] == pytest.approx(1 - d.cdf(77.5))


def test_holdout_and_delayed_label_cannot_leak():
    ev = event()
    data = [Sample(FROZEN - 100 - i, 2.0) for i in range(20)]
    clean = fit(data, ev.decision)
    assert clean.n == 20 and clean.bias == 2 and clean.sd == 1
    assert (
        fit(data + [Sample(FROZEN, 80), Sample(ev.decision - 1, 1000)], ev.decision)
        == clean
    )
    assert fit(data[:19] + [Sample(FROZEN + 2, 0)], ev.decision) is None
    assert fit(data, FROZEN - 10000) is None


def test_reject_future_forecast():
    ev = event()
    assert estimate(ev, Forecast(70, ev.decision - 1, ev.decision + 1), []) is None
    assert (
        estimate(ev, Forecast(70, ev.decision - 1, ev.decision), [Sample(1, 2)] * 20)
        is None
    )
    valid = estimate(ev, Forecast(70, 1, 2), [Sample(1, 2)] * 20)
    assert valid[0] == pytest.approx(distribution(ev.bins, NormalDist(72, 1)))


def test_price_and_cost():
    ev = event()
    assert market_probs(ev.bins) == pytest.approx([1 / 6] * 6)
    assert fee(0.5, 0.07, date(2026, 7, 1)) == 0.0875
    assert fee(0.5, 0.07, date(2026, 5, 1)) == 0.09
    a = choose(ev, [0.11, 0.12, 0.4, 0.1, 0.1, 0.17])
    assert a.i == 2 and a.side == "yes" and a.price == 0.15 and follows(ev, a)
    # A rejected later candle must not reroute the trade into the second best bin.
    b = list(ev.bins)
    b[2] = replace(b[2], next_ask=0.55)
    alt = replace(ev, bins=tuple(b))
    assert choose(alt, [0.11, 0.12, 0.4, 0.1, 0.1, 0.17]) == a and not follows(alt, a)
    b[2] = replace(b[2], bid=0.65, ask=0.7, next_bid=0.67, next_ask=0.7)
    alt = replace(ev, bins=tuple(b))
    c = choose(alt, [0.18, 0.18, 0.05, 0.18, 0.18, 0.23])
    assert c.side == "no" and c.price == pytest.approx(0.35) and follows(alt, c)
    assert not market_probs([replace(b[2], ask=None)])
    assert blend([0.1, 0.9], [0.3, 0.7]) == pytest.approx([0.2, 0.8])
