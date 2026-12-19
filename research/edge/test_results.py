from edge.results import resolved


def test_terminal():
    k = dict(
        ticker="A",
        result="yes",
        status="finalized",
        settlement_ts="2026-12-18T00:00:00Z",
        settlement_value_dollars="1.00",
    )
    assert resolved("K", k)[2] == 1
    assert not resolved("K", dict(k, status="closed"))
    assert not resolved("K", dict(k, settlement_value_dollars="0"))
    p = dict(
        clobTokenIds='["1","2"]',
        slug="a",
        outcomePrices='["0","1"]',
        closed=True,
        automaticallyResolved=True,
        closedTime="2026-12-18T00:00:00Z",
    )
    assert resolved("P", p)[0] == "P:1" and resolved("P", p)[2] == 0
    assert not resolved("P", dict(p, outcomePrices='["0.5","0.5"]'))
