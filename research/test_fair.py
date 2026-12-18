import pytest
from fair import devig, sports, threshold, fed, nyc, cleveland, barrier


def game():
    pair = [
        dict(
            side=side,
            odds=odds,
            market_id="a",
            value=points,
            line_status="normal",
            book_parent_id=1,
        )
        for side, odds, points in [("home", -110, -3.5), ("away", -110, 3.5)]
    ]
    return dict(
        status="scheduled",
        start_time="2026-12-19T00:00:00Z",
        home_team_id=1,
        away_team_id=2,
        teams=[
            dict(id=1, abbr="MEM", display_name="Grizzlies"),
            dict(id=2, abbr="HOU", display_name="Rockets"),
        ],
        markets={
            str(i): dict(event=dict(spread=[dict(v, book_parent_id=i) for v in pair]))
            for i in range(3)
        },
    )


def test_lines():
    assert devig(-110, -110) == 0.5
    assert devig(-150, 130) > 0.5
    g = game()
    markets = {"nba-hou-mem-2026-12-18-spread-home-3pt5 / Grizzlies": "P:1"}
    odds = sports("nba", [g], markets, 1797620000)
    assert set(odds) == {"K:KXNBASPREAD-26DEC18HOUMEM-MEM4", "P:1"}
    assert all(v[0] == 0.5 for v in odds.values())
    g["markets"]["1"]["event"]["spread"][0]["line_status"] = "closed"
    assert not sports("nba", [g], markets, 1797620000)
    assert not sports("nba", [game()], markets, 1797642000)


def test_models():
    assert threshold(0, 1, 0) == 0.5
    assert fed(4.14, 95.735) == pytest.approx(0.5)
    assert fed(4.14, 94) is None
    assert threshold(0, 0.1, 0.05) < 0.31
    assert barrier("K:KXWTI-26DEC2118-T80.49") == 80.49
    assert barrier("K:KXCPI-26DEC-T-0.1") == -0.1
    assert sum(nyc(44).values()) == pytest.approx(1)
    assert (
        cleveland(
            "<tr><td>December 2026</td><td>0.05</td><td>0.24</td><td>0.16</td><td>0.28</td><td>12/18</td></tr>",
            "December 2026",
        )
        == 0.05
    )


def test_moneyline_and_total_mapping():
    g = game()
    for i, market in g["markets"].items():
        market["event"]["moneyline"] = [
            dict(r, value=0) for r in market["event"]["spread"]
        ]
        market["event"]["total"] = [
            dict(r, side=side, value=219.5)
            for r, side in zip(market["event"]["spread"], ("over", "under"))
        ]
    labels = {
        "nba-hou-mem-2026-12-18-total-219pt5 / Over": "P:total",
        "nba-hou-mem-2026-12-18 / Rockets": "P:away",
    }
    prices = sports("nba", [g], labels, 1797620000)
    assert prices["K:KXNBATOTAL-26DEC18HOUMEM-220"] == prices["P:total"]
    assert prices["K:KXNBAGAME-26DEC18HOUMEM-HOU"] == prices["P:away"]
    for v in g["markets"].values():
        for line in v["event"]["moneyline"]:
            line["book_parent_id"] = 1
    assert "P:away" not in sports("nba", [g], labels, 1797620000)
