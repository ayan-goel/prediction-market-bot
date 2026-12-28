from datetime import datetime

import pytest

from baseball.sample import build, rate_at


def fixture():
    game = dict(gamePk=123, gameDate="2026-08-25T01:40:00Z",
                gameInfo=dict(firstPitch="2026-08-25T01:41:00Z"),
                teams=dict(home=dict(team=dict(id=136), score=6),
                           away=dict(team=dict(id=143), score=3)))
    key = "KXMLBGAME-26AUG242140PHISEA"
    ticker = key + "-SEA"
    event = dict(event_ticker=key, series_ticker="KXMLBGAME", mutually_exclusive=True,
                 fee_multiplier_override=1, fee_type_override="quadratic_with_maker_fees")
    market = dict(event_ticker=key, ticker=ticker, status="finalized", market_type="binary",
                  result="yes", settlement_value_dollars="1.0000", yes_sub_title="Seattle",
                  rules_primary="If Seattle wins the Philadelphia vs Seattle professional baseball game originally scheduled for Aug 24, 2026 at 9:40 PM EDT, then the market resolves to Yes.",
                  open_time="2026-08-24T01:00:00Z", close_time="2026-08-25T04:30:00Z",
                  settlement_ts="2026-08-25T04:31:00Z")
    candles = dict(ticker=ticker, candlesticks=[
        dict(end_period_ts=1787620200, yes_bid={"close": ".47"}, yes_ask={"close": ".48"})])
    return [game], {136: "SEA", 143: "PHI"}, {ticker: market}, {key: event}, [], {ticker: candles}


def test_missing_future_quote_does_not_remove_current_game():
    rows, _ = build(*fixture())
    row, = rows
    assert (row.day, row.bid, row.ask, row.next_bid, row.rate) == ("2026-08-24", .47, .48, None, .07)


@pytest.mark.parametrize("field,value", [
    ("result", "no"), ("settlement_value_dollars", ".5"),
    ("open_time", "2026-08-25T01:11:00Z"), ("rules_primary", "If the other team wins"),
])
def test_mismatched_market_is_excluded(field, value):
    inputs = fixture()
    next(iter(inputs[2].values()))[field] = value
    assert not build(*inputs)[0]


def test_in_play_and_ambiguous_games_are_excluded():
    inputs = fixture()
    inputs[0][0]["gameInfo"]["firstPitch"] = "2026-08-25T01:11:00Z"
    assert not build(*inputs)[0]
    inputs = fixture()
    inputs[0].append(inputs[0][0])
    assert not build(*inputs)[0]


def test_fee_changes_and_event_overrides():
    changes = [dict(series_ticker="KXMLBGAME", scheduled_ts=f"2026-08-0{d}T00:00:00Z",
                    fee_type="quadratic_with_maker_fees", fee_multiplier=m)
               for d, m in [(7, .5), (1, 1)]]
    when = datetime.fromisoformat("2026-08-07T00:00:00Z").timestamp()
    assert rate_at({}, changes, when - 1) == .07
    assert rate_at({}, changes, when) == .035
    assert rate_at(dict(fee_multiplier_override=1), changes, when) == .07
    with pytest.raises(ValueError):
        rate_at(dict(fee_type_override="unknown"), changes, when)


def test_mistimed_candle_is_not_substituted():
    inputs = fixture()
    next(iter(inputs[-1].values()))["candlesticks"][0]["end_period_ts"] += 60
    row, = build(*inputs)[0]
    assert row.bid is None and row.ask is None
    assert row.next_ask == .48


def test_timestamp_must_have_an_offset():
    inputs = fixture()
    inputs[0][0]["gameDate"] = "2026-08-24T21:40:00"
    with pytest.raises(ValueError, match="ambiguous timestamp"):
        build(*inputs)


def test_missing_price_roundtrips_without_trailing_delimiters(tmp_path):
    from baseball.sample import read_games, write_games

    rows, _ = build(*fixture())
    path = tmp_path / "games.tsv"
    write_games(path, rows)
    assert list(read_games(path)) == rows
    assert path.read_text().endswith("NA\n")
