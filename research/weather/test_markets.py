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
