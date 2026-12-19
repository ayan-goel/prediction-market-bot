import pytest

from edge import calibration as c


def test_schedule_independent_of_realized_close():
    assert c.schedule("KXBTC15M-26NOV301915") == c.START + 900
    assert c.schedule("KXHIGHNY-26NOV30") == c.START + 5 * 3600 - 60
    assert c.schedule("KXINX-26DEC01H1600") == c.START + 21 * 3600
    assert c.schedule("KXINX-26DEC01H1500") is None


def test_censor_crossing_settlement_and_earlier_quotes():
    assert c.partition(c.SPLIT - 60, c.SPLIT) is None
    assert c.partition(c.SPLIT, c.SPLIT + 60) == "holdout"
    assert c.partition(c.START - 60, c.START) is None
    assert c.partition(c.END - 60, c.END) is None
    assert c.partition(c.START, c.START + 60) == "train"


def test_only_two_sided_closing_quotes():
    bar = dict(yes_bid=dict(close_dollars="0.05"), yes_ask=dict(close_dollars="0.15"))
    assert c.touch(bar) == (500, 1500)
    for bid in ("0.15", "0.16", "0"):
        bar["yes_bid"]["close_dollars"] = bid
        assert c.touch(bar) is None
    assert c.touch(dict(price=dict(close_dollars="0.5"))) is None


def test_poly_requires_final_binary_yes_orientation():
    m = dict(closed=True, resolutionStatus="resolved", outcomes='["No","Yes"]',
             outcomePrices='["1","0"]', clobTokenIds='["99","88"]')
    assert c.poly_yes(m) == ("88", 0)
    assert c.poly_yes(dict(m, resolutionStatus="disputed")) is None
    assert c.poly_yes(dict(m, outcomePrices='["0.5","0.5"]')) is None


def point(minutes, bid, ask, yes=1, instrument="BTC"):
    expiry = c.START + 24 * 3600
    m = c.Market("Kalshi", "crypto", "EVENT", instrument, c.START, expiry, expiry + 120, yes)
    return c.Point(m, expiry - minutes * 60, (bid + ask) / 20000, bid, ask)


def test_tail_first_once_and_independent_windows():
    early = point(360, 8900, 9100)
    late = point(60, 9400, 9600)
    swing = point(1, 100, 300)
    rows = [late, early, swing]
    assert c.select(rows, "buy_favorite", 90, "all") == [early]
    assert c.select(rows, "buy_favorite", 95, "all") == [late]
    assert c.select(rows, "buy_favorite", 90, "last_hour") == [late]
    assert c.select(rows, "buy_favorite", 95, "earlier") == []
    assert c.select(rows, "sell_longshot", 95, "all") == [swing]


def test_costs_touch_complement_and_rounded_fees():
    sale = c.trade(point(1, 400, 600, 0), "sell_longshot")
    assert sale["paid"] == 0.96
    assert sale["fee"] == 0.0135
    assert sale["net"] == pytest.approx(0.1865)
    assert sale["dollar_hours"] == pytest.approx(4.8135 * 3 / 60)
    fav = point(1, 9400, 9600)
    assert c.trade(fav, "buy_favorite")["paid"] == 0.96
    assert c.trade(fav, "fade_favorite")["paid"] == 0.06
    assert c.trade(fav, "fade_favorite")["gross"] == pytest.approx(-0.30)


def test_cash_risk_and_dependency():
    trades = [c.trade(point(i, 9400, 9600, 1, str(i)), "buy_favorite") for i in (1, 5)]
    stats = c.risk(trades)
    assert stats["peak"] == pytest.approx(9.627)
    assert stats["events"] == 1
    assert stats["net_ex_best_event"] == pytest.approx(0)
    assert stats["net_plus_cent_cost"] == pytest.approx(2 * 0.1365)
    assert stats["annualized_pct"] == pytest.approx(100 * 8760 * 0.373 / (4.8135 * 10 / 60))
    assert c.risk([])["annualized_pct"] is None


def test_forecast_calibration():
    stats = c.score([point(5, 900, 1100, 0), point(5, 7900, 8100, 1, "ETH")])
    assert stats["mean_p"] == pytest.approx(0.45)
    assert stats["yes_rate"] == 0.5
    assert stats["brier"] == pytest.approx(0.025)
    assert stats["ece"] == pytest.approx(0.15)


def test_no_poly_scenarios_or_duplicate_rows(tmp_path):
    m = c.Market("Polymarket", "weather", "NY", "token", c.START,
                 c.START + 12 * c.HOUR, c.START + 15 * c.HOUR, 0)
    sample = [point(1, 9400, 9600), point(5, 9000, 9200),
              c.Point(m, c.START + 6 * c.HOUR, 0.95)]
    ledger, trades = c.scenarios(sample)
    assert len(ledger) == 72
    assert all(t["net"] is None for t in ledger if t["venue"] == "Polymarket")
    assert all(t["instrument"] == "BTC" for t in trades)
    assert len({t["variant"] for t in trades}) == len(trades)
    c.write_points(tmp_path, sample)
    assert c.read_points(tmp_path) == sample


def test_poly_does_not_use_last_partial_hour():
    class Fake:
        def get(self, url, **params):
            assert params["end"] == expiry - c.HOUR
            return {"data": [
                dict(timestamp=expiry - 2 * c.HOUR, price=0.6, resolution_seconds=c.HOUR),
                dict(timestamp=expiry - 61 * 60, price=0.9, resolution_seconds=60),
            ]}
    expiry = c.START + 17 * c.HOUR
    m = c.Market("Polymarket", "crypto", "BTC", "token", c.START, expiry, expiry + 120, 1)
    assert c.prices(Fake(), [m]) == {"token": {expiry - c.HOUR: (0.6, 0, 0)}}


def test_old_gamma_status_field_and_weather_rule():
    m = dict(closed=True, umaResolutionStatus="resolved", outcomes='["Yes","No"]',
             outcomePrices='["1","0"]', clobTokenIds='["99","88"]')
    assert c.poly_yes(m) == ("99", 1)
    assert c.poly_yes(dict(m, resolutionStatus="disputed")) is None
    expiry = c.schedule("KXHIGHNY-26DEC01")
    rule = "The Last Trading Time will be 11:59 PM local time on December 01, 2026"
    assert c.valid_close("KXHIGHNY", expiry, expiry + 3660, rule)
    assert not c.valid_close("KXHIGHNY", expiry, expiry - 60, rule)
    assert not c.valid_close("KXHIGHNY", expiry, expiry + 3660, "")


def test_stressed_day_concentration():
    first = c.trade(point(1, 9400, 9600), "buy_favorite")
    second = c.trade(point(5, 9400, 9600), "buy_favorite")
    second["entry"] -= 86400
    second["settled"] -= 86400
    stats = c.risk([first, second])
    assert stats["stress_ex_best_day"] == pytest.approx(0.1365)
    assert stats["stress_positive_days"] == 2


def test_batch_limit_with_sparse_dates():
    ms = [c.Market("Kalshi", "crypto", f"E{i}", str(i), c.START + 900 * i,
                   c.START + 900 * (i + 1), c.START + 900 * (i + 1) + 5, 0)
          for i in range(0, 200, 2)]
    groups = list(c.batches(ms))
    assert [m for g in groups for m in g] == ms
    for g in groups:
        ticks = (g[-1].expiry - c.samples(g[0])[0]) // 60 + 2
        assert len(g) <= 100 and ticks * len(g) < 10000
