from datetime import date, datetime, timezone

import pytest

from weather import markets


DAY = date(2026, 7, 31)
NY = "KXHIGHNY"
EVENT = "KXHIGHNY-26JUL31"


@pytest.fixture
def sample():
    event = dict(
        series_ticker=NY,
        event_ticker=EVENT,
        mutually_exclusive=True,
        settlement_sources=[dict(
            name="NWS Climatological Report",
            url="https://forecast.weather.gov/product.php?site=OKX&product=CLI&issuedby=NYC",
        )],
    )
    obs = dict(station="KNYC", valid="2026-07-31", high=85, product="202608010625-KOKX-CDUS41-CLINYC")
    rows = []
    for suffix, kind, low, high, words in [
        ("T82", "less", None, 82, "less than 82"),
        ("B82.5", "between", 82, 83, "between 82-83"),
        ("B84.5", "between", 84, 85, "between 84-85"),
        ("B86.5", "between", 86, 87, "between 86-87"),
        ("B88.5", "between", 88, 89, "between 88-89"),
        ("T89", "greater", 89, None, "greater than 89"),
    ]:
        win = suffix == "B84.5"
        rows.append(dict(
            event_ticker=EVENT, ticker=f"{EVENT}-{suffix}", strike_type=kind,
            floor_strike=low, cap_strike=high, market_type="binary", status="finalized",
            rules_primary=(
                "If the highest temperature recorded in Central Park, New York for July 31, 2026 "
                "as reported by the National Weather Service's Climatological Report (Daily), "
                f"is {words}°, then the market resolves to Yes."
            ),
            rules_secondary="The corresponding NWS Climatological Report (Daily)",
            settlement_ts="2026-08-01T12:01:10.94099Z", expiration_value="85.00",
            settlement_value_dollars="1.0000" if win else "0.0000",
            result="yes" if win else "no",
            open_time="2026-07-30T14:00:00Z", close_time="2026-08-01T04:59:00Z",
        ))
    return event, rows, obs


def test_partition_and_common_high(sample):
    event, rows, obs = sample
    rows[2]["expiration_value"] = ""
    result = markets.verify(NY, DAY, event, rows[::-1], obs)
    assert [(m["low"], m["high"]) for m in result] == [
        (None, 81), (82, 83), (84, 85), (86, 87), (88, 89), (90, None)
    ]
    assert [m["yes"] for m in result] == [0, 0, 1, 0, 0, 0]
    assert {m["actual"] for m in result} == {85}
    assert {m["decision"] for m in result} == {1785502800}
    # A label cannot enter training a fraction of a second before settlement.
    assert result[0]["settlement"] == int(datetime(2026, 8, 1, 12, 1, 11, tzinfo=timezone.utc).timestamp())


@pytest.mark.parametrize("change", [
    lambda e, rows, o: rows.pop(),
    lambda e, rows, o: rows.__setitem__(0, rows[1]),
    lambda e, rows, o: rows[1].update(floor_strike=83),
    lambda e, rows, o: rows[2].update(rules_primary="The Weather Company"),
    lambda e, rows, o: rows[2].update(rules_secondary="The Weather Company"),
    lambda e, rows, o: rows[0].update(expiration_value="85.5"),
    lambda e, rows, o: rows[1].update(expiration_value="84.00"),
    lambda e, rows, o: rows[2].update(status="voided"),
    lambda e, rows, o: rows[0].update(result="yes", settlement_value_dollars="1.0000"),
    lambda e, rows, o: rows[2].update(settlement_value_dollars="0.5000"),
    lambda e, rows, o: e.update(fee_multiplier_override=2),
    lambda e, rows, o: e["settlement_sources"][0].update(url="https://weather.com/kalshi"),
    lambda e, rows, o: o.update(high=84),
    lambda e, rows, o: o.update(product="202608010625-KOKX-CDUS41-CLILGA"),
])
def test_reject_inconsistent_event(sample, change):
    change(*sample)
    with pytest.raises(ValueError):
        markets.verify(NY, DAY, *sample)


def test_civil_time():
    for series, hour in [(NY, 13), ("KXHIGHCHI", 14), ("KXHIGHDEN", 15), ("KXHIGHLAX", 16)]:
        assert markets.decision(series, DAY) == datetime(2026, 7, 31, hour, tzinfo=timezone.utc).timestamp()


def test_only_exact_closes_without_filling_missing_sides():
    def candle(ts, bid=None, ask=None):
        return dict(end_period_ts=ts, yes_bid={"close": bid, "open": ".40"}, yes_ask={"close": ask})

    data = dict(ticker="X", candlesticks=[
        candle(180, ".02", ".03"), candle(60, ".14", ".15"), candle(120, "0.0000", None)
    ])
    assert markets.quotes("X", 120, data) == ("0.0000", None, ".02", ".03")
    assert markets.quotes("X", 240, data) == (None, None, None, None)
    with pytest.raises(ValueError):
        markets.quotes("Y", 120, data)
    data["candlesticks"].append(candle(120, ".50", ".51"))
    with pytest.raises(ValueError):
        markets.quotes("X", 120, data)


def test_series_fee_guard():
    info = dict(ticker=NY, fee_type="quadratic", fee_multiplier=1)
    assert markets.taker_rate(NY, info, []) == "0.07"
    with pytest.raises(ValueError):
        markets.taker_rate(NY, dict(info, fee_multiplier=0.5), [])
    with pytest.raises(ValueError):
        markets.taker_rate(NY, info, [{"scheduled_ts": "2026-06-01"}])


def test_replay_paginated_snapshot_with_missing_minute(tmp_path, sample, monkeypatch):
    import json

    event, rows, obs = sample
    monkeypatch.setattr(markets, "DAYS", [DAY])
    monkeypatch.setattr(markets, "SITES", {NY: markets.SITES[NY]})
    (tmp_path / "candles").mkdir()

    def cache(name, obj):
        (tmp_path / (name + ".json")).write_text(json.dumps(obj))

    cache(NY, dict(series=dict(ticker=NY, fee_type="quadratic", fee_multiplier=1)))
    cache(NY + "-fees", dict(series_fee_change_arr=[]))
    cache(NY + "-events", dict(events=[event], cursor=""))
    cache("KNYC-cli", dict(results=[obs]))
    cache(NY + "-0", dict(markets=rows[:4], cursor="next"))
    cache(NY + "-1", dict(markets=rows[4:], cursor=""))
    for row in rows:
        cache("candles/" + row["ticker"], dict(ticker=row["ticker"], candlesticks=[]))

    output = tmp_path / "markets.tsv"
    markets.run(tmp_path, output, offline=True)
    lines = output.read_text().splitlines()
    assert len(lines) == 7
    assert lines[0].split("\t") == (
        "series day ticker decision settlement low high actual yes bid ask next_bid next_ask rate".split()
    )
    assert lines[1].split("\t")[5:] == ["", "81", "85", "0", "", "", "", "", "0.07"]
    # Missing files indicate a partial download. Empty API results alone count as missing quotes.
    with pytest.raises(FileNotFoundError):
        markets.run(tmp_path / "incomplete", output, offline=True)
    assert output.read_text().splitlines() == lines


def test_retry_and_reuse_cache(tmp_path, monkeypatch):
    from requests import Response

    class Session:
        attempts = 0

        def get(self, url, params, timeout):
            self.attempts += 1
            response = Response()
            response.status_code = 429 if self.attempts == 1 else 200
            response.headers["Retry-After"] = "5"
            response._content = b'{"candlesticks":[]}'
            return response

    pauses = []
    monkeypatch.setattr(markets.time, "sleep", pauses.append)
    session = Session()
    archive = markets.Archive(tmp_path, session, False)
    for _ in range(2):
        assert archive.get("candles/X", "/historical/markets/X/candlesticks") == {"candlesticks": []}
    assert session.attempts == 2
    assert 5 in pauses
