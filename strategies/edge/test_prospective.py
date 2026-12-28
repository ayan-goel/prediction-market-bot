from edge.prospective import append, kalshi_contract, poly_contract
from datetime import datetime, timezone
import json


def test_prior_manifest_and_clocks(tmp_path):
    current = 1800000000
    fmt = lambda t: datetime.fromtimestamp(t, timezone.utc).isoformat()
    k = dict(
        ticker="KXBTC15M-1",
        open_time=fmt(current),
        close_time=fmt(current + 900),
        status="active",
    )
    rate = {"KXBTC15M": {"fee_type": "quadratic", "fee_multiplier": 1}}
    assert kalshi_contract(k, rate, current)["taker"] == 0.07
    assert not kalshi_contract(k, rate, current - 900)
    p = dict(
        slug=f"btc-updown-15m-{current}",
        endDate=fmt(current + 900),
        active=True,
        closed=False,
        acceptingOrders=True,
        enableOrderBook=True,
        clobTokenIds='["1","2"]',
        outcomes='["Up","Down"]',
        feesEnabled=True,
        feeSchedule={"rate": 0.05, "exponent": 1, "takerOnly": True},
    )
    assert poly_contract(p, current)["id"] == "P:1"
    assert not poly_contract(dict(p, outcomes='["Down","Up"]'), current)
    m = tmp_path / "markets.jsonl"
    append(m, [{"id": "a"}])
    append(m, [{"id": "a"}, {"id": "b"}])
    assert [json.loads(line)["id"] for line in m.read_text().splitlines()] == ["a", "b"]
