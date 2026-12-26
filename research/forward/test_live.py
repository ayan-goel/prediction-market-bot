from datetime import date, datetime, timedelta, timezone

import pytest

from forward import live


DAY = date(2026, 12, 26)
NOW = int(datetime(2026, 12, 26, tzinfo=timezone.utc).timestamp())
KEY = "KXHIGHCHI-26DEC26"


def hourly():
    start = datetime(2026, 12, 26, 6, tzinfo=timezone.utc)
    return {"properties": {"updateTime": "2026-12-25T22:00:00Z", "periods": [
        {"startTime": (start + timedelta(hours=i)).isoformat(),
         "temperature": 45 if i == 15 else 37, "temperatureUnit": "F"}
        for i in range(24)]}}


def market():
    return dict(ticker=KEY + "-B45.5", event_ticker=KEY, strike_type="between",
                market_type="binary", status="active", result="", volume_24h_fp="210.50",
                floor_strike=45, cap_strike=46, open_time="2026-12-25T15:00:00Z",
                close_time="2026-12-27T05:59:00Z",
                rules_primary="If the maximum temperature recorded at Chicago (CLIMDW) for Dec 26, 2026, is between 45-46° fahrenheit according to The Weather Company, then the market resolves to Yes.")


def test_nws_requires_entire_local_day_and_known_issue():
    data = hourly()
    assert live.high(data, DAY, "Chicago", NOW)[0] == 45
    data["properties"]["periods"].pop()
    with pytest.raises(ValueError):
        live.high(data, DAY, "Chicago", NOW)
    data = hourly()
    data["properties"]["updateTime"] = "2026-12-26T00:00:01Z"
    with pytest.raises(ValueError):
        live.high(data, DAY, "Chicago", NOW)


def test_gate_requires_quiet_open_contract_and_exact_rules():
    assert .25 < live.predict(market(), KEY, DAY, "Chicago (CLIMDW)", 45, NOW) < .27
    for change in (dict(status="finalized"), dict(result="yes"), dict(volume_24h_fp="1000.01"),
                   dict(rules_primary="other station"), dict(floor_strike=44),
                   dict(close_time="2026-12-25T20:00:00Z")):
        assert live.predict(market() | change, KEY, DAY, "Chicago (CLIMDW)", 45, NOW) is None


def test_book_uses_complementary_no_bid_and_visible_quantity():
    raw = dict(yes_dollars=[["0.27", "20"]], no_dollars=[["0.71", "15"]])
    assert live.book(raw) == dict(bid=.27, ask=.29, bid_size=20., ask_size=15.)
    assert live.book(raw | dict(no_dollars=[])) is None
    assert live.book(raw | dict(no_dollars=[[".73", "10"]])) is None


def test_journal_is_append_only_and_detects_edits(tmp_path):
    file = tmp_path / "tape.jsonl"
    with live.Journal(file) as j:
        j.append("forecast", {"event": KEY})
    before = file.read_bytes()
    with live.Journal(file) as j:
        j.append("execution", {"event": KEY})
    assert file.read_bytes().startswith(before)
    file.write_bytes(file.read_bytes().replace(b"CHI", b"NYC"))
    with pytest.raises(ValueError):
        with live.Journal(file):
            pass


def quote():
    return dict(ticker=KEY+"-B45.5", probability=.4, bid=.24, ask=.26, ask_size=2,
                bid_size=2, received=NOW)


def test_trade_selection_and_late_depth():
    q = quote()
    order = live.choose([q], NOW)
    assert order == dict(ticker=q["ticker"], side="yes", price=.26, fee=.0135)
    assert live.choose([q | dict(ask_size=1)], NOW) is None
    assert live.choose([q], NOW+61) is None
    assert live.choose([q | dict(probability=.27)], NOW) is None
    assert live.choose([q | dict(probability=.1)], NOW)["price"] == .76
    assert live.fill(order, q, 5)
    for book, delay in [(q, 4), (q, 91), (None, 5), (q | dict(ask=.27), 6),
                        (q | dict(ask_size=1), 7)]:
        assert not live.fill(order, book, delay)


def test_only_consistent_post_decision_payout_scores():
    q = quote()
    m = dict(ticker=q["ticker"], status="finalized", result="yes",
             settlement_value_dollars="1", settlement_ts="2026-12-27T15:00:00Z")
    assert live.payout(q["ticker"], m, NOW, NOW+172800) == 1
    assert live.payout(q["ticker"], m, NOW, NOW+10) is None
    assert live.payout(q["ticker"], m | dict(result="no"), NOW, NOW+172800) is None


def test_restarts_and_resolution_do_not_rewrite_forecasts(tmp_path, monkeypatch):
    path = tmp_path / "tape.jsonl"
    m = market()
    event = dict(event_ticker=KEY, series_ticker="KXHIGHCHI", mutually_exclusive=True)
    data = dict(event=event, markets=[m])
    now = [NOW]
    monkeypatch.setattr(live.time, "time", lambda: now[0])
    monkeypatch.setattr(live.time, "sleep", lambda n: now.__setitem__(0, now[0]+n))
    monkeypatch.setattr(live, "SITES", {})
    monkeypatch.setattr(live, "depth", lambda ticker: quote() | {"received": now[0]})
    monkeypatch.setattr(live, "get", lambda url: (data, now[0]))
    d = dict(event=KEY, quotes=[quote() | dict(close=NOW+3600)], order=live.choose([quote()], NOW))
    with live.Journal(path) as journal:
        journal.append("forecast", d)
    with live.Journal(path) as journal:
        live.cycle(journal)
        assert journal.rows[-1]["data"]["filled"]
        now[0] += 172800
        live.cycle(journal)
        assert len(journal.rows) == 2
        m.update(status="finalized", result="yes", settlement_value_dollars="1",
                 settlement_ts="2026-12-27T15:00:00Z")
        live.cycle(journal)
        live.cycle(journal)
        assert [r["kind"] for r in journal.rows] == ["forecast", "execution", "score"]
        assert journal.rows[-1]["data"]["net"] == .7265
        assert journal.rows[-1]["data"]["scores"][0]["market_brier"] == .5625


def test_no_trade_is_still_scored_and_no_side_payout():
    q = quote() | dict(probability=.1)
    d = dict(event=KEY, quotes=[q], order=live.choose([q], NOW))
    outcomes = {q["ticker"]: 0}
    assert live.score(d, outcomes, True)["net"] == .2272
    r = live.score(d, outcomes, False)
    assert r["net"] == 0 and r["scores"][0]["model_brier"] == pytest.approx(.01)


def test_first_live_batch_is_reproducible(tmp_path):
    from pathlib import Path

    source = Path(__file__).resolve().parents[2] / "reports/forward/2026-12-25.jsonl"
    path = tmp_path / "snapshot.jsonl"
    path.write_bytes(source.read_bytes())
    with live.Journal(path) as journal:
        assert len(journal.rows) == 14
        events = set()
        for decision, check in zip(journal.rows[::2], journal.rows[1::2], strict=True):
            d, x = decision["data"], check["data"]
            assert d["event"] == x["event"] and d["event"] not in events
            events.add(d["event"])
            assert live.choose(d["quotes"], decision["recorded"]) == d["order"]
            for q in d["quotes"]:
                assert d["issued"] <= d["received"] <= q["received"] <= decision["recorded"] < q["close"]
                assert 0 <= float(q["volume"]) <= 1000 and 0 < q["bid"] < q["ask"] < 1
            assert x["later"]["received"] >= decision["recorded"] + 5
            assert live.fill(d["order"], x["later"], x["delay"]) == x["filled"]
