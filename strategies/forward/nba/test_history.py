from datetime import date

from forward.nba.history import tip, ticker


def test_eastern_date_and_team_aliases():
    assert ticker(date(2026,1,15),"NY","GS") == "KXNBAGAME-26JAN15NYKGSW-GSW"
    assert tip("2026-01-16T03:00:00Z").date() == date(2026,1,15)
