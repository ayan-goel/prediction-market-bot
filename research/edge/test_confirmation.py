from edge.confirmation import cohort, compare_horizons
from edge.execution import Spec, Tick, UNIT


def test_short_cohort():
    m = Spec("K:KXBTC15M-abc", "x", "crypto", 1800, 0.07, 0, 1)
    assert cohort(m) == ("BTC", 900)
    p = m._replace(key="P:123")
    assert cohort(p, "eth-updown-15m-900 / Up") == ("ETH", 900)
    assert cohort(p, "eth-updown-15m-0 / Up") is None

    def t(us):
        return Tick(
            us,
            1,
            0,
            940000,
            960000,
            6000000,
            8000000,
            0,
            0,
            940000,
            960000,
            6000000,
            8000000,
            0,
            0,
            0,
            0,
            0,
            0,
        )

    rows = list(
        compare_horizons(
            m, [t(1200 * UNIT), t(1500 * UNIT)], (1810 * UNIT, 1), 1900 * UNIT
        )
    )
    assert len(rows) == 2 and all(x.entry == 1200 * UNIT + 250000 for x in rows)
    assert all(x.pnl > 0 for x in rows)
    assert list(compare_horizons(m, [t(1201 * UNIT)], None, 1900 * UNIT)) == []
