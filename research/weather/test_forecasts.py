from datetime import date
from weather.forecasts import SITES, clock, daily_grid, point, climate


def test_standard_and_civil_time():
    day = date(2026, 7, 15)
    start, decision = clock(day, SITES["KXHIGHNY"])
    assert decision - start == 8 * 3600
    assert decision % 86400 == 13 * 3600
    _, west = clock(day, SITES["KXHIGHLAX"])
    assert west - decision == 3 * 3600


def test_archive_grid_matches_climate_window():
    from datetime import datetime, timezone

    day = date(2026, 7, 15)
    run = int(datetime(2026, 7, 15, tzinfo=timezone.utc).timestamp())
    grid = dict(
        utc_offset_seconds=0,
        hourly=dict(
            time=[run + i * 3600 for i in range(48)],
            temperature_2m_gfs_global=list(range(48)),
        ),
        hourly_units=dict(temperature_2m_gfs_global="°F"),
    )
    assert daily_grid(grid, "gfs_global", day, SITES["KXHIGHNY"]) == 28
    grid["hourly"]["temperature_2m_gfs_global"][6] = None
    assert daily_grid(grid, "gfs_global", day, SITES["KXHIGHNY"]) is None


def test_point_date_station_and_publication():
    issued = 1784096880
    text = "Central Park-New York NY\n40.78N  73.97W Elev. 16 ft\n228 AM EDT Wed Jul 15 2026\n\nDate     Wed 07/15/26    Thu 07/16/26\nEDT 3hrly\nUTC 3hrly\n\nMax/Min      98    77   92\n"
    assert point(text, issued, SITES["KXHIGHNY"]) == 98
    assert point(text, issued + 86400, SITES["KXHIGHNY"]) is None
    assert point(text.replace("40.78N", "41.78N"), issued, SITES["KXHIGHNY"]) is None
    assert point(text.replace("Max/Min", "Min/Max"), issued, SITES["KXHIGHNY"]) is None
    assert point(text, issued + 7 * 3600, SITES["KXHIGHNY"]) is None


def test_cli_excludes_partial_daily_report():
    text = "CLIMATE SUMMARY FOR JULY 15 2026...\nTEMPERATURE (F)\n YESTERDAY \n  MAXIMUM    90  251 PM"
    assert climate(text) == (date(2026, 7, 15), 90)
    assert climate(text.replace("YESTERDAY", "TODAY")) is None
