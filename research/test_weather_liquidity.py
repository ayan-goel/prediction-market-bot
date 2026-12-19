import csv
import json
from datetime import datetime, timezone
from decimal import Decimal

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


def read_rows(path):
    with path.open() as file:
        return list(csv.DictReader(file, delimiter="\t"))


def cached(tmp_path, trades):
    data = {"at": AT.isoformat(), "pages": 2, "trades": trades}
    (tmp_path / "20260701T13Z.json").write_text(json.dumps(data))


def test_coverage_distinguishes_silence_from_absent_windows(tmp_path):
    cached(tmp_path, [trade(), trade()])
    liquidity.export(tmp_path, tmp_path)
    coverage = read_rows(tmp_path / "liquidity_coverage.tsv")
    assert len(coverage) == 644
    assert {(row["series_ticker"], row["target_date"]) for row in coverage
            if row["complete"] == "1"} == {
        (series, "2026-07-01") for series in ("KXHIGHNY", "KXHIGHMIA", "KXHIGHPHIL")
    }
    rows = read_rows(tmp_path / "liquidity.tsv")
    assert len(rows) == 1
    assert rows[0]["series_ticker"] == "KXHIGHNY"
    assert rows[0]["taker_side"] == "yes"


@pytest.mark.parametrize("change", [
    {"count_fp": "0"}, {"count_fp": "Infinity"}, {"yes_price_dollars": "0.11"},
    {"taker_book_side": "ask"}, {"trade_id": ""}, {"count_fp": "7.00"},
])
def test_export_rejects_corrupt_or_conflicting_prints(tmp_path, change):
    cached(tmp_path, [trade(), trade(**change)])
    with pytest.raises(ValueError):
        liquidity.export(tmp_path, tmp_path)


def test_exact_price_same_direction_proxy_preserves_fractions(tmp_path):
    cached(tmp_path, [
        trade(count_fp="2.49"), trade("2"),
        trade("3", taker_book_side="ask", taker_outcome_side="no", count_fp="7.00"),
        trade("4", yes_price_dollars="0.0990", no_price_dollars="0.9010"),
        trade("5", ticker="KXHIGHNY-26JUL01-B94.5"),
    ])
    liquidity.export(tmp_path, tmp_path)
    rows = read_rows(tmp_path / "liquidity.tsv")
    assert liquidity.proxy_volume(rows, NY, "YES", 0.10) == Decimal("4.99")
    assert liquidity.proxy_volume(rows, NY, "no", "0.90") == 7
    assert liquidity.proxy_volume(rows, NY, "no", "0.10") == 0
    with pytest.raises(ValueError):
        liquidity.proxy_volume(rows, NY, "bid", "0.10")


def test_unexpected_response_cannot_be_recorded_as_zero_trades():
    with pytest.raises(ValueError):
        liquidity.collect_window(AT, ["KXHIGHNY"], lambda p: {"cursor": "", "trades": {}})


def test_aborted_pagination_is_incomplete_and_retried(tmp_path, monkeypatch):
    monkeypatch.setattr(liquidity, "windows", lambda: [(AT, ("KXHIGHNY",))])
    monkeypatch.setattr(liquidity.clock, "sleep", lambda seconds: None)
    responses = iter([
        dict(cursor="more", trades=[trade()]),
        dict(cursor=None, trades=[]),
        dict(cursor="", trades=[]),
    ])

    class Response:
        def raise_for_status(self):
            pass

        def json(self):
            return next(responses)

    monkeypatch.setattr(liquidity.requests.Session, "get", lambda *a, **kw: Response())
    for complete in ("0", "1", "1"):
        liquidity.download(tmp_path)
        liquidity.export(tmp_path, tmp_path)
        assert read_rows(tmp_path / "liquidity_coverage.tsv")[0]["complete"] == complete
        assert not read_rows(tmp_path / "liquidity.tsv")
