from edge.runner import run_market, fallback, quote_signal
from edge.execution import Spec, Tick
from collections import Counter
import pytest


def t(us):
    return Tick(
        us,
        0,
        0,
        900000,
        920000,
        10**7,
        10**7,
        0,
        0,
        900000,
        920000,
        10**7,
        10**7,
        900000,
        920000,
        10**7,
        10**7,
        0,
        0,
    )


def test_markets():
    m = Spec("K:demo", "event", "sports", 1200, 0.07, 0, 1)
    row = {"mid": 0.91, "ttl": 1100, "venue": "K"}
    got = set(quote_signal(row, m, None, True))
    assert ("favorite", 1, "hold") in got
    assert ("last_hour", 1, "hold") in got
    outcomes = (1300000000, 1)
    # Buying at the offer incurs both the spread and a taker fee.
    assert fallback(5, 1, outcomes, 1400000000) == (1300000000, 1)
    assert fallback(5, -1, outcomes, 1400000000) == (1300000000, 0)
    assert fallback(5, -1, outcomes, 1200000000) is None
    rows = []
    attempts = Counter()
    run_market(
        m,
        [t(60000000), t(120000000), t(180000000)],
        outcomes,
        [],
        1400000000,
        lambda r: [("signal", 1, "take")],
        rows.append,
        attempts,
        True,
    )
    assert sum(r.strategy == "favorite" for r in rows) == 1
    trade = next(r for r in rows if r.strategy == "signal")
    assert trade.end - trade.entry == 60000000
    assert trade.pnl == pytest.approx(-0.1 - trade.fee - trade.exit_fee)


def test_missing_exit_is_not_a_free_sale():
    m = Spec("K:demo", "event", "sports", 2000, 0.07, 0, 1)
    rows = []
    run_market(
        m,
        [t(60000000), t(120000000)._replace(bq250=0)],
        None,
        [],
        1400000000,
        lambda r: [("signal", 1, "take")],
        rows.append,
        Counter(),
        True,
    )
    assert [r.pnl for r in rows if r.strategy == "signal"] == [None]
