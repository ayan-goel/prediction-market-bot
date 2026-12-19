from datetime import datetime, timezone

import pytest

from weather import liquidity


def test_local_days_use_four_synchronized_windows():
    batches = list(liquidity.windows())
    assert len(batches) == 92 * 4
    assert sum(len(group) for _, group in batches) == 92 * 7
    assert batches[0][0].month == 7
    for month in ("05", "06", "07"):
        for hour, series in (
            (13, {"KXHIGHNY", "KXHIGHMIA", "KXHIGHPHIL"}),
            (14, {"KXHIGHCHI", "KXHIGHAUS"}),
            (15, {"KXHIGHDEN"}),
            (16, {"KXHIGHLAX"}),
        ):
            at = datetime.fromisoformat(f"2026-{month}-01T{hour}:00Z")
            assert set(dict(batches)[at]) == series


AT = datetime(2026, 7, 1, 13, tzinfo=timezone.utc)
NY = "KXHIGHNY-26JUL01-T92"


def trade(key="1", when="00:01", ticker=NY, **kwargs):
    return dict(
        trade_id=key,
        created_time=f"2026-07-01T13:{when}Z",
        ticker=ticker,
        is_block_trade=False,
        taker_outcome_side="yes",
        taker_book_side="bid",
        yes_price_dollars="0.1000",
        no_price_dollars="0.9000",
        count_fp="2.50",
    ) | kwargs


def test_paginate_all_markets_and_keep_only_target_inclusive_window():
    pages = {
        "": dict(cursor="next", trades=[
            trade("a", "01:00.000001"), trade("b", "01:00"),
            trade("c", "00:59", ticker="KXHIGHCHI-26JUL01-T93"),
            trade("d", ticker="KXHIGHNY-26JUL02-T92"),
        ]),
        "next": dict(cursor="", trades=[
            trade("e", ticker="KXHIGHNYX-26JUL01-T92"),
            trade("f", is_block_trade=True), trade("g"), trade("h", "00:00.999999"),
        ]),
    }
    result = liquidity.collect_window(AT, ["KXHIGHNY"], lambda params: pages[params["cursor"]])
    assert result["pages"] == 2
    assert [row["trade_id"] for row in result["trades"]] == ["b", "g"]


def test_no_complete_window_on_pagination_error():
    def stalled(params):
        return {"cursor": "repeated", "trades": [trade()]}

    with pytest.raises(ValueError):
        liquidity.collect_window(AT, ["KXHIGHNY"], stalled)
