import pytest
from edge.execution import (
    order,
    exit_price,
    cost,
    settle_trade,
    Tick,
    Spec,
    Trade,
    stats,
)


def market():
    return Spec("K:C", "evt", "Sports", 999999, 0.07, 0.0175, 1)


def tick():
    return Tick(
        60000000,
        0,
        0,
        400000,
        440000,
        6000000,
        9000000,
        12000000,
        0,
        400000,
        440000,
        6000000,
        9000000,
        400000,
        460000,
        8000000,
        5000000,
        1500000,
        0,
    )


def test_fill_prices_and_queues():
    t = tick()
    assert order(t, market(), 1, "take")[:2] == (0.44, 5)
    assert order(t, market(), -1, "take")[:2] == (0.6, 5)
    assert order(t._replace(aq250=4999999), market(), 1, "take") is None
    assert order(t._replace(ask250=445000), market(), 1, "take") is None
    assert order(t, market(), 1, "make")[:2] == (0.4, 1.5)
    assert order(t, market(), -1, "make") is None
    assert exit_price(t, 1, 5) == 0.4
    assert exit_price(t, -1, 5) == 0.56
    assert cost(market(), 0.4, 5, False) == pytest.approx(0.084)
    assert cost(market(), 0.4, 5, True) == pytest.approx(0.021)


def test_fee_and_capital():
    entry = Trade("x", "cluster", "K:C", 1, 5, 0.44, 0.0863, 1000000, 0, None, 0)
    paid = settle_trade(entry, market(), 2000000, 1, True)
    assert abs(paid.pnl - 2.7137) < 1e-7
    rows = [
        paid,
        paid._replace(entry=1500000, end=3000000, pnl=-1),
        entry._replace(entry=4000000),
    ]
    s = stats(rows, 5000000)
    assert s["closed"] == 2 and s["unresolved"] == 1 and s["hit"] == 0.5
    assert s["peak"] == pytest.approx(4.5726)
    assert s["drawdown"] == 1 and s["floor"] == pytest.approx(1.7137 - 2.2863)
