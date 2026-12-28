import csv
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from weather.blend import forecast, maximum, read_station, select

DAY = date(2026, 7, 31)
CARD = """ KAUS    NBM V5.0 NBE GUIDANCE    7/31/2026  0600 UTC
        SAT 01| SUN 02| MON 03| TUE 04| WED 05| THU 06| FRI 07| SAT CLIMO
 UTC    00  12| 00  12| 00  12| 00  12| 00  12| 00  12| 00  12| 00
 FHR    18  30| 42  54| 66  78| 90 102|114 126|138 150|162 174|186
 TXN   100  76| 99  76| 99  76|101  77|100  76| 99  76| 98  74| 98  74 96
"""


def test_month_rollover_and_three_digit_high():
    assert maximum(CARD, "KAUS", DAY) == 100
    older = CARD.replace("V5.0", "V4.3").replace("7/31", "5/01").replace(
        "SAT 01", "SAT 02"
    ).replace("100", " 64")
    assert maximum(older, "KAUS", date(2026, 5, 1)) == 64


@pytest.mark.parametrize("old,new", [
    ("KAUS", "KATT"), ("7/31", "7/30"), ("0600", "0000"), ("NBE", "NBS"),
    ("SAT 01", "SUN 02"), ("UTC    00", "UTC    12"), ("18  30", "42  54"),
    ("TXN", "TMP"), ("100", "-99"), ("100", "   "), ("100", "999"),
])
def test_no_substitution_for_wrong_or_missing_field(old, new):
    assert maximum(CARD.replace(old, new), "KAUS", DAY) is None


def test_repeated_station_requires_agreement():
    assert maximum(CARD * 2, "KAUS", DAY) == 100
    assert maximum(CARD + CARD.replace("100", " 98"), "KAUS", DAY) is None


def test_archive_timestamp_and_buffer():
    issued = datetime(2026, 7, 31, 6, tzinfo=UTC)
    assert forecast(CARD, "KAUS", DAY, issued.replace(minute=47)) == (
        "KXHIGHAUS", "2026-07-31", "nbm", int(issued.timestamp()),
        int(issued.replace(hour=10).timestamp()), 100,
    )
    for invalid in (issued.replace(hour=5), issued.replace(hour=9, minute=46),
                    issued.replace(hour=14)):
        assert forecast(CARD, "KAUS", DAY, invalid) is None


def test_truncated_high_is_not_a_smaller_number():
    assert maximum(CARD.split("100")[0] + "10", "KAUS", DAY) is None


def test_archive_range_and_metadata():
    class Response:
        status_code = 206
        headers = {"Last-Modified": "Fri, 31 Jul 2026 06:46:52 GMT"}
        content = CARD.encode("ascii")

        def raise_for_status(self):
            pass

    class Archive:
        def get(self, url, headers, timeout):
            assert url.endswith("/blend.20260731/06/text/blend_nbetx.t06z")
            start, end = map(int, headers["Range"].split("=")[1].split("-"))
            assert start < 8014527 < end
            assert end - start < 32768
            return Response()

    text, modified = read_station(Archive(), "KAUS", DAY)
    assert text == CARD
    assert modified == datetime(2026, 7, 31, 6, 46, 52, tzinfo=UTC)
    Response.status_code = 200
    with pytest.raises(ValueError):
        read_station(Archive(), "KAUS", DAY)


def test_previous_cycle_uses_target_high_and_preserves_original_times():
    stamp = datetime(2026, 7, 31, 6, 45, tzinfo=UTC)
    target = date(2026, 8, 1)
    assert forecast(CARD, "KAUS", DAY, stamp, target) == (
        "KXHIGHAUS", "2026-08-01", "nbm", int(stamp.replace(minute=0).timestamp()),
        int(stamp.replace(hour=10, minute=0).timestamp()), 99,
    )
    for damaged in ("SUN 02", "42  54", " 99  76"):
        text = CARD.replace(damaged, " " * len(damaged))
        assert forecast(text, "KAUS", DAY, stamp, target) is None
    assert forecast(CARD, "KAUS", DAY, stamp, date(2026, 8, 2)) is None


def test_selection_prefers_fresh_and_never_uses_late_bulletins():
    first = datetime(2026, 7, 31, 6, 45, tzinfo=UTC)
    second = datetime(2026, 8, 1, 6, 45, tzinfo=UTC)
    new = CARD.replace("7/31", "8/01").replace("SAT 01", "SUN 02")

    def highs(t1, t2):
        bulletins = [
            (DAY, {"KAUS": (CARD, t1)}),
            (second.date(), {"KAUS": (new, t2)}),
        ]
        return [row[-1] for row in select(bulletins)]

    assert highs(first, second) == [100, 100]
    assert highs(first, second.replace(hour=14)) == [100, 99]
    assert highs(first.replace(hour=14), second.replace(hour=14)) == []


def test_export_covers_each_day_once_before_local_decision():
    zones = {
        "KXHIGHNY": "New_York",
        "KXHIGHPHIL": "New_York",
        "KXHIGHMIA": "New_York",
        "KXHIGHCHI": "Chicago",
        "KXHIGHAUS": "Chicago",
        "KXHIGHDEN": "Denver",
        "KXHIGHLAX": "Los_Angeles",
    }
    expected = {
        (series, date(2026, 5, 1) + timedelta(days=i))
        for series in zones for i in range(92)
    }
    path = Path(__file__).resolve().parents[2] / "reports/weather/blend.tsv"
    with path.open() as stream:
        rows = csv.reader(stream, delimiter="\t")
        assert next(rows) == ["series", "day", "source", "issued", "available", "forecast"]
        for series, day, source, issued, available, high in rows:
            target = date.fromisoformat(day)
            expected.remove((series, target))
            assert source == "nbm" and 0 <= int(high) <= 150
            cutoff = datetime.combine(target, time(9), ZoneInfo("America/" + zones[series]))
            cycle = datetime.combine(target, time(6), UTC)
            if day in ("2026-05-05", "2026-05-07"):
                cycle -= timedelta(days=1)
            assert int(issued) == cycle.timestamp()
            assert int(available) == (cycle + timedelta(hours=4)).timestamp()
            assert int(available) < cutoff.timestamp()
    assert not expected
