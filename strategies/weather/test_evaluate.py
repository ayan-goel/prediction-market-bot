import pytest
from datetime import date
from weather.forecasts import SITES, clock
from weather.evaluate import event_from, forecasts, reliability, quote_scores, interval
from weather.study import Prediction
from weather.pricing import Forecast, Fit


def sample():
    day = date(2026, 7, 18)
    t = clock(day, SITES["KXHIGHNY"])[1]
    return [
        dict(
            series="KXHIGHNY",
            day=str(day),
            ticker=f"x{i}",
            decision=t,
            settlement=t + 86400,
            low=lo,
            high=hi,
            actual=84,
            yes=int(i == 3),
            bid=0.12,
            ask=0.22,
            next_bid=0.1,
            next_ask=0.24,
            rate=0.07,
        )
        for i, (lo, hi) in enumerate(
            [("", 79), (80, 81), (82, 83), (84, 85), (86, 87), (88, "")]
        )
    ]


def test_partition():
    rows = sample()
    assert event_from(rows[::-1]).bins[0].ticker == "x0"
    with pytest.raises(ValueError):
        event_from(rows[:-1])
    with pytest.raises(ValueError):
        event_from([dict(rows[0], yes=1), *rows[1:]])
    with pytest.raises(ValueError):
        event_from([dict(rows[0], high=80), *rows[1:]])
    with pytest.raises(ValueError):
        event_from([dict(r, decision=r["decision"] + 1) for r in rows])


def test_score_same_quotes():
    e = event_from(sample())
    pred = Prediction(e, "nbm", Forecast(84, 1, 2), Fit(50, 0, 1), [0, 0, 0, 1, 0, 0])
    rows = list(quote_scores(pred))
    assert len(rows) == 6 and sum(r["model_loss"] for r in rows) == 0
    assert sum(r["market_loss"] for r in rows) > 0
    assert sum(r["n"] for r in reliability(rows)) == 12
    assert interval([0.05] * 31) == pytest.approx((0.05, 0.05))


def test_reject_future_and_duplicate():
    row = dict(
        day="2026-07-18",
        series="KXHIGHNY",
        source="nbm",
        issued=10,
        available=20,
        forecast=86,
    )
    assert len(forecasts([row])) == 1
    with pytest.raises(ValueError):
        forecasts([row, row])
    with pytest.raises(ValueError):
        forecasts([dict(row, available=2000000000)])


def test_delayed_source_or_missing_metadata_cannot_qualify():
    from weather.evaluate import released

    sample = dict(
        series="KXHIGHNY",
        day="2026-07-18",
        source="gfs_global",
        issued=10,
        available=20,
    )
    proof = dict(
        series="KXHIGHNY",
        day="2026-07-18",
        source="gfs_global",
        last_modified=15,
        verified="1",
    )
    assert list(released([sample], [])) == []
    assert list(released([sample], [proof])) == [sample]
    assert list(released([sample], [dict(proof, last_modified=21)])) == []
    assert (
        list(released([sample], [dict(proof, last_modified="NA", verified="0")])) == []
    )
