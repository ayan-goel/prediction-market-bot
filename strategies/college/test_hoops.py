from college.hoops import odds, ratings, probability


def test_line_de_vig_and_no_leakage():
    assert odds(-110,-110) == .5
    games = [dict(home="a", away="b", day="2026-12-01", margin=12, neutral=False, small=True)]*6
    later = dict(home="b", away="a", day="2026-12-14", margin=20, neutral=False, small=True)
    assert ratings(games, "2026-12-15") == ratings(games+[later], "2026-12-15")
    assert probability(ratings(games, "2026-12-15"), games[0]) > .5
