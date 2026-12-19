import pytest
from audit import summarize


def test_matches_settled_and_unsettled_balances():
    stats = [
        dict(id="K:a", position=0, cash=1.99, fees=0.01, pnl=1.99, outcome=1),
        dict(id="P:b", position=-5, cash=2, fees=0, pnl=-3, outcome=-1),
    ]
    trades = [
        dict(index=0, us=10, quantity=5, price=0.6, fee=0.01, position=5, cash=-3.01),
        dict(index=1, us=15, quantity=-5, price=0.4, fee=0, position=-5, cash=2),
    ]
    payouts = {"K:a": (20, 1), "P:b": (30, 0)}
    checked = summarize(stats, trades, payouts, 29)
    assert checked["pnl"] == pytest.approx(-1.01) and checked["remaining"] == 1
    assert summarize(stats, trades, payouts, 30)["pnl"] == pytest.approx(3.99)
    with pytest.raises(ValueError):
        summarize(stats, trades, {"K:a": (9, 1)}, 30)
    with pytest.raises(ValueError):
        summarize(stats, [dict(trades[0], fee=0.02), trades[1]], payouts, 29)
