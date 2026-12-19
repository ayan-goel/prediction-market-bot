from datetime import UTC, date, datetime

import pytest

from weather.blend import forecast, maximum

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
    from weather.blend import read_station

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
