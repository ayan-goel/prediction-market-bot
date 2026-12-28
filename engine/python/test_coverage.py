from fair import sports
from test_fair import game
from references import calendar_sources
from datetime import date


def test_college_mapping():
    sample = game()
    quotes = sports(
        "ncaab",
        [sample],
        {"cbb-hou-mem-2026-12-18-spread-home-3pt5 / Grizzlies": "P:a"},
        1797620000,
    )
    assert set(quotes) == {"K:KXNCAAMBSPREAD-26DEC18HOUMEM-MEM4", "P:a"}


def test_dates_and_draws():
    sample = game()
    for market in sample["markets"].values():
        market["event"]["moneyline"] = [
            dict(v, value=0) for v in market["event"]["spread"]
        ]
    prices = sports("nfl", [sample], {}, 1797620000)
    assert not any("GAME" in k for k in prices)
    calls = dict(calendar_sources({}, set(), 0, date(2026, 12, 19), days=2))
    assert len(calls) == 10 and "nba_20261220" in calls
