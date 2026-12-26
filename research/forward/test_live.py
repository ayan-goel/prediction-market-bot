from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import json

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
