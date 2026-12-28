import json
from copy import deepcopy

import pytest

from edge.ingame import (
    contracts, estimates, games, prior_scale, read_manifest, remaining, rows, unix_us,
)


def game(away="NY", home="WSH"):
    return {
        "date": "2026-12-19T00:00Z",
        "id": "123",
        "competitors": [
            {"homeAway": side, "team": {"id": key, "abbreviation": abbr, "name": name}}
            for side, key, abbr, name in (
                ("away", "1", away, "Knicks"),
                ("home", "2", home, "Wizards"),
            )
        ],
    }


def test_exact_market_and_first_named_token(tmp_path):
    manifest = tmp_path / "markets.jsonl"
    manifest.write_text(
        '{"id":"K:KXNBAGAME-26DEC18NYKWAS-WAS","label":"KXNBAGAME-26DEC18NYKWAS-WAS","main":true}\n'
        '{"id":"P:1","label":"nba-nyk-was-2026-12-18 / Knicks","main":true}\n'
        '{"id":"P:2","label":"nba-nyk-was-2026-12-18 / Nets","main":true}\n'
        '{"id":"P:3","label":"nba-nyk-was-2026-12-18-spread-away-2pt5 / Knicks","main":true}\n'
        '{"id":"P:4","label":"nba-was-nyk-2026-12-18 / Knicks","main":true}\n'
    )
    assert contracts("nba", game(), read_manifest(manifest)) == {
        "K:KXNBAGAME-26DEC18NYKWAS-WAS": True,
        "P:1": False,
    }
    g = game()
    assert list(games({"events": [{"id": "123", "competitions": [g]}]})) == [g]
    g["date"] = "2026-12-19T05:00Z"
    assert not list(games({"events": [{"id": "123", "competitions": [g]}]}))


def test_neutral_site_team_order():
    g = game("FAU", "LUC")
    g["competitors"][0]["team"]["displayName"] = "Florida Atlantic Owls"
    g["competitors"][1]["team"]["displayName"] = "Loyola Chicago Ramblers"
    labels = {
        "KXNCAAMBGAME-26DEC18LCHIFAU-FAU": "K:KXNCAAMBGAME-26DEC18LCHIFAU-FAU",
        "cbb-flatl-loych-2026-12-18 / Florida Atlantic Owls": "P:1",
    }
    assert contracts("ncaab", g, labels) == {v: False for v in labels.values()}


def play(at, home=0, value=0):
    return {
        "wallclock": at,
        "period": {"number": 1},
        "clock": {"displayValue": "11:00"},
        "homeScore": home,
        "awayScore": 0,
        "team": {"id": "2"},
        "scoreValue": value,
        "scoringPlay": bool(value),
    }


def test_delayed_prefix_only_and_score_consistency():
    g = game()
    t = "2026-12-19T00:15:00Z"
    plays = [play(t), play(t, 2, 2), play("2026-12-19T00:15:05Z", 4)]
    values = estimates("nba", g, plays, 16)
    assert list(values) == [unix_us(t) + 60_000_000]
    assert 0.5 < next(iter(values.values())) < 1
    later = play("2026-12-19T00:20:00Z", 5, 3)
    extra = estimates("nba", g, plays + [later], 16)
    assert list(extra.items())[:-1] == list(values.items())
    # A missing scoring time must not advance the score at the previous timestamp.
    assert estimates("nba", g, plays + [play(None, 5, 3)], 16) == values


def test_clocks_endgame_and_backdated_play():
    assert remaining("nhl", 3, "4:00") == 960
    assert remaining("nba", 3, "12.5") == 732.5
    assert remaining("ncaab", 2, "4:00") == 240
    t = "2026-12-19T01:00:00Z"
    plays = [play(t), play("2026-12-19T00:59:59Z", 2, 2)]
    assert min(estimates("nba", game(), plays, 16)) == unix_us(t) + 60_000_000
    for period in (4, 5):
        end = play(t)
        end["period"]["number"] = period
        end["clock"]["displayValue"] = "3:00"
        assert not estimates("nba", game(), [end], 16)


def test_reject_mismatched_summary():
    g = game()
    mismatch = deepcopy(g)
    mismatch["competitors"][0]["team"]["id"] = "8"
    summary = {"header": {"id": "123", "competitions": [mismatch]}, "plays": []}
    with pytest.raises(ValueError):
        list(rows("nba", g, summary, {"P:1": False}, 16))


def test_reference_columns_and_orientation():
    g = game()
    t = "2026-12-19T01:00:00Z"
    summary = {
        "header": {"id": "123", "competitions": [g]},
        "plays": [play(t, 2, 2)],
        "winprobability": [{"homeWinPercentage": 0.99}],
    }
    a, b = list(rows("nba", g, summary, {"P:1": False, "K:2": True}, 16))
    assert a[:3] == (unix_us(t) + 60_000_000, unix_us(t) + 180_000_000, "P:1")
    assert a[4:] == ("ingame_nba", 1)
    assert a[3] + b[3] == pytest.approx(1)
    assert a[3] < 0.5 < b[3] < 0.99


def test_scale_frozen_before_the_slate(tmp_path):
    for d in range(10, 17):
        g = game()
        g.update(id=str(d), date=f"2026-12-{d}T23:00Z", status={"type": {"completed": True}})
        for i, team in enumerate(g["competitors"]):
            team["linescores"] = [{"value": v} for v in (0, 0, 0, i * d, 200 * d * i)]
        wrong_day = dict(g, date="2026-12-19T00:00Z", id="999")
        events = [{"id": x["id"], "competitions": [x]} for x in (g, wrong_day)]
        (tmp_path / f"nba-2026-12-{d}.json").write_text(json.dumps({"events": events}))
    assert prior_scale(tmp_path, "nba") == pytest.approx((7, (28 / 6) ** 0.5))


def test_impossible_game_clock_and_ambiguous_label(tmp_path):
    p = play("2026-12-19T00:00:30Z", 2, 2)
    p["period"]["number"] = 3
    assert not estimates("nba", game(), [p], 16)
    manifest = tmp_path / "markets.jsonl"
    row = '{"id":"P:1","label":"nba-nyk-was-2026-12-18 / Knicks","main":true}\n'
    manifest.write_text(row + row.replace("P:1", "P:2"))
    assert not contracts("nba", game(), read_manifest(manifest))
