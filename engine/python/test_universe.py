from universe import kalshi, poly, freeze


def test_binary():
    p = dict(
        active=True,
        closed=False,
        acceptingOrders=True,
        enableOrderBook=True,
        clobTokenIds='["1","2"]',
        slug="one",
        orderMinSize=5,
        endDate="2027-01-01T00:00:00Z",
        feesEnabled=True,
        feeSchedule=dict(rate=0.05, exponent=1, takerOnly=True),
    )
    assert poly(p)["id"] == "P:1"
    assert poly(p)["maker"] == 0
    assert poly(dict(p, acceptingOrders=False)) is None


def test_schedule():
    k = dict(
        ticker="S-E-A",
        event_ticker="S-E",
        volume_24h_fp="2.0",
        close_time="2027-01-01T00:00:00Z",
    )
    assert kalshi(k, {})["maker"] is None
    fees = {"S": dict(fee_type="quadratic_with_maker_fees", fee_multiplier=1)}
    assert kalshi(k, fees)["maker"] == 0.0175
    assert kalshi(dict(k, ticker="KXMVE-X"), fees) is None


def test_fixed(tmp_path):
    path = tmp_path / "markets.jsonl"
    freeze(path, [dict(id="K:A", expiry=5)])
    freeze(path, [dict(id="K:A", expiry=7), dict(id="P:B", expiry=10)])
    import json

    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert rows[0]["expiry"] == 5 and rows[0]["main"] and not rows[1]["main"]


def test_cohort_filter():
    from universe import selected

    rows = [
        dict(id="K:1", volume=0),
        dict(id="P:1", volume=0),
        dict(id="K:2", volume=0.1),
    ]
    assert [r["id"] for r in selected(rows, False)] == ["P:1", "K:2"]
    assert len(selected(rows, True)) == 3
