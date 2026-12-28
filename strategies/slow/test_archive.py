from slow.archive import fixtures


def test_match_at_london_kickoff_only():
    rows = [dict(Date="27/12/2026", Time="14:00", HomeTeam="Coventry", AwayTeam="Chelsea", FTR="A",
                 BFECH="4", BFECD="4", BFECA="2")]
    g, = fixtures(rows)
    assert g["key"] == "KXEPLGAME-26DEC27COVCFC"
    assert g["start"] == 1798380000
    assert g["benchmark"] == [.25,.25,.5]
