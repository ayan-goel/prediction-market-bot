"""Synthetic decision rows only. The execution replay owns fills and exits."""

import re
from datetime import datetime, timezone

import pytest

from edge.micro import STRATEGIES, signals


def utc(time):
    return (
        int(datetime.fromisoformat(time).replace(tzinfo=timezone.utc).timestamp())
        * 10**6
    )


def row(**changes):
    values = dict(
        us=utc("2026-01-05 15:00"),
        venue="K",
        bid=0.49,
        ask=0.51,
        bq=25,
        aq=25,
        buy=0,
        sell=0,
        ttl=None,
        prev_bid=None,
        prev_ask=None,
        prev_bq=None,
        prev_aq=None,
        mid5=None,
    )
    values.update(changes)
    values["mid"] = (values["bid"] + values["ask"]) / 2
    values["spread"] = values["ask"] - values["bid"]
    if values["prev_bid"] is None or values["prev_ask"] is None:
        values["prev_mid"] = None
    else:
        values["prev_mid"] = (values["prev_bid"] + values["prev_ask"]) / 2
    return values


def emitted(**changes):
    records = list(signals(row(**changes)))
    assert len({slug for slug, _, _ in records}) == len(records)
    assert all(slug in STRATEGIES for slug, _, _ in records)
    return {slug: (side, style) for slug, side, style in records}


def mirror(r):
    # Relabeling complementary outcomes must flip every side and preserve eligibility.
    other = r.copy()
    for prefix in ("", "prev_"):
        for a, b in (("bid", "ask"), ("ask", "bid"), ("mid", "mid")):
            value = r[prefix + a]
            other[prefix + b] = None if value is None else 1 - value
        other[prefix + "bq"], other[prefix + "aq"] = r[prefix + "aq"], r[prefix + "bq"]
    other["buy"], other["sell"] = r["sell"], r["buy"]
    other["mid5"] = None if r["mid5"] is None else 1 - r["mid5"]
    return other


CASES = [
    (
        dict(
            prev_bid=0.44, prev_ask=0.46, mid5=0.40, aq=24, buy=50, sell=50, venue="P"
        ),
        {
            "jump_fade": -1,
            "jump_follow": 1,
            "thin_jump_fade": -1,
            "busy_jump_follow": 1,
            "five_min_fade": -1,
            "five_min_follow": 1,
            "make_jump_fade": -1,
            "poly_jump_fade": -1,
        },
    ),
    (
        dict(prev_bid=0.475, prev_ask=0.485, bid=0.48, ask=0.52, bq=24, buy=1, sell=1),
        {"spread_shock_fade": -1, "make_wide": 1},
    ),
    (
        dict(
            bid=0.49,
            ask=0.50,
            bq=100,
            buy=20,
            sell=5,
            prev_bid=0.49,
            prev_ask=0.50,
            prev_aq=100,
            ttl=3600,
        ),
        {
            "book_follow": 1,
            "book_fade": -1,
            "flow_follow": 1,
            "flow_fade": -1,
            "book_flow": 1,
            "absorption": -1,
            "queue_drop": 1,
            "make_book": 1,
            "make_flow_fade": -1,
            "make_last_hour": 1,
            "kalshi_book": 1,
        },
    ),
    (
        dict(venue="P", bq=100, ask=0.50, ttl=3601),
        {
            "poly_book": 1,
            "book_follow": 1,
            "book_fade": -1,
            "make_book": 1,
            "make_before_last_hour": 1,
        },
    ),
]


@pytest.mark.parametrize("changes,expected", CASES)
def test_directions_and_execution_styles(changes, expected):
    assert emitted(**changes) == {
        slug: (side, "make" if slug.startswith("make_") else "take")
        for slug, side in expected.items()
    }
    assert set(signals(mirror(row(**changes)))) == {
        (slug, -side, style) for slug, (side, style) in emitted(**changes).items()
    }


# UTC inputs cover daylight time, standard time, and a local date behind UTC.
WINDOWS = [
    ("2026-07-01 15:59", set()),
    ("2026-07-01 16:00", {"flow_afternoon"}),
    ("2026-01-05 22:59", {"flow_afternoon"}),
    ("2026-01-05 23:00", {"flow_evening"}),
    ("2026-01-06 04:59", {"flow_evening"}),
    ("2026-01-06 05:00", {"flow_overnight"}),
    ("2026-01-06 11:00", set()),
    ("2026-07-04 04:00", {"flow_weekend", "flow_holiday", "flow_overnight"}),
    ("2026-12-09 18:29", {"flow_afternoon"}),
    ("2026-12-09 18:30", {"flow_afternoon", "flow_pre_fomc"}),
    ("2026-12-09 19:00", {"flow_afternoon", "flow_post_fomc"}),
    ("2026-12-09 19:30", {"flow_afternoon"}),
    ("2026-06-17 18:00", {"flow_afternoon", "flow_post_fomc"}),
    ("2027-06-17 18:00", {"flow_afternoon"}),
]


@pytest.mark.parametrize("stamp,windows", WINDOWS)
def test_time_filters(stamp, windows):
    baseline = emitted(sell=25)
    assert emitted(us=utc(stamp), sell=25) == {
        **baseline,
        **{slug: (-1, "take") for slug in windows},
    }
    assert not emitted(us=utc(stamp))


def test_registry_is_complete_and_each_variant_has_an_example():
    covered = {slug for _, expected in CASES for slug in expected}
    covered.update(slug for _, windows in WINDOWS for slug in windows)
    assert set(STRATEGIES) == covered
    for slug, fields in STRATEGIES.items():
        assert re.fullmatch("[a-z0-9_]+", slug)
        assert isinstance(fields, tuple) and len(fields) == 4
        assert all(isinstance(field, str) and field.strip() for field in fields)


def test_missing_lags_are_not_zeros_and_decisions_are_stateless():
    r = row(prev_bid=0.49, prev_bq=None, mid5=0.47)
    before = r.copy()
    assert list(signals(r)) == [("five_min_follow", 1, "take")]
    assert r == before
    assert not emitted()
    assert list(signals(r)) == [("five_min_follow", 1, "take")]


def test_jump_filters_and_spread_widening_are_independent():
    assert not emitted(prev_bid=0.440001, prev_ask=0.460001, mid5=0.470001)
    found = emitted(prev_bid=0.44, prev_ask=0.46, buy=50, sell=49.999999)
    assert "thin_jump_fade" not in found and "busy_jump_follow" not in found
    assert not emitted(prev_bid=0.45, prev_ask=0.51)
    assert not emitted(prev_bid=0.476, prev_ask=0.486, bid=0.48, ask=0.52)


def test_volume_share_and_absorption_boundaries():
    assert not emitted(buy=24.999999)
    assert not emitted(buy=19.999999, sell=5.000001)
    assert not emitted(bq=99.999999)
    found = emitted(buy=20, sell=5, prev_bid=0.48, prev_ask=0.50, aq=100)
    assert "book_flow" not in found and "absorption" not in found
    assert "absorption" in emitted(buy=25, prev_bid=0.480001, prev_ask=0.500001)


def test_queue_drops_require_matching_prices_and_unique_direction():
    assert not emitted(prev_bid=0.49, prev_bq=99.999999)
    assert not emitted(prev_bid=0.489999, prev_bq=100)
    assert not emitted(prev_bid=0.49, prev_bq=100, prev_ask=0.51, prev_aq=100)
    assert emitted(prev_bid=0.49, prev_bq=100) == {"queue_drop": (-1, "take")}


def test_wide_requires_two_way_prints_and_an_unambiguous_shorter_queue():
    assert not emitted(ask=0.52, buy=1, sell=1)
    assert not emitted(ask=0.52, buy=1, aq=24)
    assert not emitted(ask=0.519999, buy=1, sell=1, aq=24)
    assert emitted(ask=0.52, buy=1, sell=1, aq=24) == {"make_wide": (-1, "make")}


def test_near_expiry_maker_uses_only_quotes_and_known_positive_ttl():
    quotes = dict(ask=0.50, bq=100)
    assert "make_last_hour" in emitted(**quotes, ttl=30)
    assert "make_book" not in emitted(bq=100, ttl=30)
    assert set(emitted(**quotes)).isdisjoint(
        {"make_last_hour", "make_before_last_hour"}
    )
    for ttl in [0, -1]:
        assert not emitted(**quotes, ttl=ttl, buy=25, mid5=0.12)
