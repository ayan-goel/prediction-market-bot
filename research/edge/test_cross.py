import json
from datetime import datetime

import pytest
from edge.cross import baskets, write


TIP = int(datetime.fromisoformat("2026-12-18T20:00:00-05:00").timestamp())


def kalshi(ticker, **updates):
    row = dict(id="K:" + ticker, label=ticker, main=True, expiry=TIP + 10800, taker=0.07)
    return row | updates


def poly(label, index=1, **updates):
    return dict(id=f"P:{index}", label=label, main=True, expiry=TIP, taker=0.05) | updates


def test_directions_cluster_and_cutoff(tmp_path):
    rows = [
        kalshi("KXNBAGAME-26DEC18HOUMEM-HOU"),
        kalshi("KXNBAGAME-26DEC18HOUMEM-MEM"),
        poly("nba-hou-mem-2026-12-18 / Rockets"),
        poly("nba-hou-mem-2026-12-18-spread-home-3pt5 / Grizzlies", 2),
        kalshi("KXNBASPREAD-26DEC18HOUMEM-MEM4"),
        kalshi("KXNBASPREAD-26DEC18HOUMEM-HOU4"),
        kalshi("KXNBATOTAL-26DEC18HOUMEM-220", expiry=TIP + 9000),
        poly("nba-hou-mem-2026-12-18-total-219pt5 / Over", 3),
    ]
    src, dst = tmp_path / "markets.jsonl", tmp_path / "pairs.tsv"
    src.write_text("".join(json.dumps(row) + "\n" for row in rows))
    write(src, dst)
    records = [line.split("\t") for line in dst.read_text().splitlines()]
    info = json.loads((tmp_path / "pairs.tsv.json").read_text())
    expected = {
        "cross_game_k": "+0,-2",
        "cross_game_p": "-0,+2",
        "cross_spread_k": "+4,-3",
        "cross_spread_p": "-4,+3",
        "cross_total_k": "+6,-7",
        "cross_total_p": "-6,+7",
    }
    assert len(records) == len({r[1] for r in records}) == 6
    assert len({r[2] for r in records}) == 1
    for slug, uid, cluster, payoff, expiry, legs in records:
        assert legs == expected[slug]
        assert len(info[slug]) == 4
        assert float(payoff) == 1
        assert int(expiry) == (TIP + (-1800 if "total" in slug else 3600)) * 1_000_000
        assert not any(ch.isspace() for ch in uid + cluster)


@pytest.mark.parametrize(
    "label,ticker",
    [
        ("cbb-butl-gtech-2026-12-18 / Butler Bulldogs", "KXNCAAMBGAME-26DEC18GTBUT-BUT"),
        ("nhl-mon-buf-2026-12-18 / Canadiens", "KXNHLGAME-26DEC18MTLBUF-MTL"),
        ("nfl-chi-buf-2026-12-19 / Bears", "KXNFLGAME-26DEC18CHIBUF-CHI"),
        ("cfb-ind-byu-2026-12-18-spread-away-1pt5 / Indiana", "KXNCAAFSPREAD-26DEC18INDBYU-IND2"),
        ("nba-chi-sas-2026-12-18-1h-spread-home-6pt5 / Spurs", "KXNBA1HSPREAD-26DEC18CHISAS-SAS7"),
        ("nba-chi-sas-2026-12-18-1h-total-107pt5 / Over", "KXNBA1HTOTAL-26DEC18CHISAS-108"),
        ("nba-chi-sas-2026-12-18-team-total-sas-119pt5 / Over", "KXNBATEAMTOTAL-26DEC18CHISAS-SAS120"),
    ],
)
def test_exact_aliases_period_and_utc_nfl_date(label, ticker):
    rows = list(baskets([poly(label), kalshi(ticker)]))
    assert [row[-1] for row in rows] == ["+1,-0", "-1,+0"]
    if "-1h-" in label:
        assert rows[0][-2] == TIP * 1_000_000


@pytest.mark.parametrize("change", [
    dict(main=False), dict(taker=None), dict(expiry=0), dict(expiry=TIP - 86400),
    dict(label="nba-hou-mem-2026-12-18-spread-away-3pt5 / Grizzlies"),
    dict(label="nba-hou-mem-2026-12-18-spread-home-3pt5 / Rockets"),
    dict(label="nba-hou-mem-2026-12-18-spread-home-4pt5 / Grizzlies"),
    dict(label="nba-hou-mem-2026-12-18-spread-home-3 / Grizzlies"),
    dict(label="nba-hou-mem-2026-12-18-1h-spread-home-3pt5 / Grizzlies"),
    dict(label="nba-hou-mem-2026-12-19-spread-home-3pt5 / Grizzlies"),
    dict(label="nba-xyz-mem-2026-12-18-spread-home-3pt5 / Grizzlies"),
])
def test_ineligible_and_mismatched_contracts(change):
    p = poly("nba-hou-mem-2026-12-18-spread-home-3pt5 / Grizzlies") | change
    assert not list(baskets([p, kalshi("KXNBASPREAD-26DEC18HOUMEM-MEM4")]))


def test_ambiguous_sources_and_late_additions():
    p = poly("nba-hou-mem-2026-12-18-total-219pt5 / Over")
    k = kalshi("KXNBATOTAL-26DEC18HOUMEM-220")
    assert not list(baskets([p, k, p | {"id": "P:2"}]))
    assert not list(baskets([p, k, kalshi("KXNBATOTAL-26DEC18MEMHOU-220")]))
    assert not list(baskets([p, k | {"main": False}]))
    assert not list(baskets([p | {"label": p["label"].replace("Over", "Under")}, k]))


def test_rejects_stale_schedule_and_uses_earliest_listed_start():
    p = poly("nba-hou-mem-2026-12-18 / Rockets")
    k = kalshi("KXNBAGAME-26DEC18HOUMEM-HOU")
    assert not list(baskets([p, k | {"expiry": TIP - 3600}]))
    assert not list(baskets([p, k | {"expiry": TIP + 16 * 3600}]))
    total = poly("nba-hou-mem-2026-12-18-total-219pt5 / Over", 2, expiry=TIP - 1800)
    assert list(baskets([p, k, total]))[0][-2] == (TIP + 1800) * 1_000_000


def test_excludes_half_point_winner_duplicates():
    p = poly("cfb-ind-byu-2026-12-18-spread-home-0pt5 / BYU")
    assert not list(baskets([p, kalshi("KXNCAAFSPREAD-26DEC18INDBYU-BYU1")]))


def test_shorter_than_normal_expiration_disables_live_window():
    p = poly("cbb-old-sala-2026-12-18 / Old Dominion Monarchs")
    k = kalshi("KXNCAAMBGAME-26DEC18ODUUSA-ODU", expiry=TIP + 9000)
    assert list(baskets([k, p]))[0][-2] == (TIP - 1800) * 1_000_000


def test_rejects_ambiguous_team_code_split():
    p = poly("cbb-nevada-ill-2026-12-18-total-145pt5 / Over")
    k = kalshi("KXNCAAMBTOTAL-26DEC18NEVILL-146")
    assert not list(baskets([k, p]))
