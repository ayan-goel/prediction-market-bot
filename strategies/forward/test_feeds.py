import pytest

from forward import feeds as f
from forward.test_signals import NOW


def test_pregame_lookup_and_exact_pair():
    teams = [dict(homeAway=side, team=dict(abbreviation=abbr), id=key)
             for side, abbr, key in [("home", "BKN", "17"), ("away", "NO", "3")]]
    game = dict(id="10", date="2026-12-26T23:00Z", status=dict(type=dict(state="pre")),
                competitions=[dict(competitors=teams)])
    assert f.games([game], NOW)["KXNBAGAME-26DEC26NOPBKN"]["id"] == "10"
    assert not f.games([game], NOW+23*3600)
    game["status"]["type"]["state"] = "in"
    assert not f.games([game], NOW)


def test_economic_rule_check():
    m = dict(floor_strike=.2, strike_type="greater", rules_primary="If the Consumer Price Index (CPI) increases by more than 0.2% in December 2026, as reported to one decimal place, then the market resolves to Yes.")
    model = dict(series="KXCPI", month="2026-12-01", mean=.25, sigma=.15)
    assert f.macro(m, "KXCPI-26DEC", model) == pytest.approx(.5)
    assert f.macro(m | dict(floor_strike=.3), "KXCPI-26DEC", model) is None


def test_price_above_cannot_be_reused_for_a_range():
    m = dict(floor_strike=50000, strike_type="between", close_time="2026-12-26T22:00:00Z",
             rules_primary="If the price is above 50000")
    assert f.coin(m, "KXBTCD", dict(spot=50000, sigma=.02), NOW) is None


def test_quiet_active_two_sided_only():
    m = dict(status="active", market_type="binary", result="", volume_24h_fp="1",
             open_time="2026-12-25T10:00:00Z", close_time="2026-12-26T22:00:00Z",
             yes_bid_dollars=".11", yes_ask_dollars=".13")
    assert f.eligible(m,NOW)
    for key, value in [("volume_24h_fp","1001"),("result","yes"),("yes_bid_dollars","0"),
                       ("status","closed"),("yes_ask_dollars",".11")]:
        assert not f.eligible(m | {key:value}, NOW)


def test_unknown_fee_and_reused_event_are_blocked(monkeypatch):
    key = "KXNBAGAME-26DEC26NOPBKN"
    event = dict(event_ticker=key, series_ticker="KXNBAGAME", fee_multiplier_override=.5)
    def fake(url):
        if "/series/" in url:
            return {"series":dict(ticker="KXNBAGAME",fee_type="quadratic",fee_multiplier=1)}, NOW
        return {"event":event, "markets":[dict(event_ticker=key)]}, NOW
    monkeypatch.setattr(f.live, "get", fake)
    with pytest.raises(ValueError,match="fees"):
        f.prepare("KXNBAGAME",key,f.Sources())
    assert not f.events("KXNBAGAME",{key})


def test_one_record_per_event_on_restart_and_category_summary(tmp_path, monkeypatch):
    from forward import live, report
    from forward.test_live import quote
    monkeypatch.setattr(live, "SITES", {})
    monkeypatch.setattr(f, "CATEGORIES", {"KXNBAGAME":"sports"})
    key = "KXNBAGAME-26DEC26NOPBKN"
    monkeypatch.setattr(f, "events", lambda series, seen: [] if key in seen else [key])
    d = dict(event=key, category="sports", quotes=[quote() | dict(close=NOW+86400)], order=None)
    monkeypatch.setattr(f, "prepare", lambda *args: d)
    with live.Journal(tmp_path / "journal") as j:
        monkeypatch.setattr(live.time,"time",lambda:NOW)
        live.cycle(j, all_feeds=True)
        live.cycle(j, all_feeds=True)
        assert len(j.rows) == 1
        assert report.summary(j.rows)["sports"]["net"] is None
        j.append("score",live.score(d,{quote()["ticker"]:1},False))
        j.append("forecast",dict(event="WX",quotes=[quote()],order=None))
        totals = report.summary(j.rows)
        assert totals["sports"]["net"] == 0
        assert totals["sports"]["market_brier"] == .5625
        assert totals["sports"]["scored"] == 1
        assert totals["weather"]["scored"] == 0


def test_public_input_precedes_quote_and_execution(monkeypatch):
    series, key = "KXPAYROLLS", "KXPAYROLLS-26DEC"
    market = dict(event_ticker=key, ticker=key+"-T100000", floor_strike=100000,
                  strike_type="greater", status="active", market_type="binary", result="",
                  volume_24h_fp="35", open_time="2026-11-19T15:00:00Z",
                  close_time="2027-01-08T13:29:00Z", yes_bid_dollars=".10", yes_ask_dollars=".12",
                  rules_primary="If the increase in total non-farm payroll employment is above 100,000 as reported by the Bureau of Labor Statistics Monthly Employment Situation Report for the month of December 2026, then the market resolves to Yes.")
    event = dict(event_ticker=key,series_ticker=series)
    rows = [dict(year="2026", period=f"M{i:02}", value=str(100000+i*100)) for i in range(11,0,-1)]
    def api(url):
        if url.endswith("/events/"+key):
            return dict(event=event,markets=[market]), NOW
        if url.endswith("/series/"+series):
            return dict(series=dict(ticker=series, fee_type="quadratic_with_maker_fees",fee_multiplier=1)), NOW
        assert url.endswith("CES0000000001")
        return dict(status="REQUEST_SUCCEEDED", Results={"series":[dict(seriesID="CES0000000001", data=rows)]}), NOW+1

    monkeypatch.setattr(f.live, "get", api)
    monkeypatch.setattr(f.live.time, "time", lambda: NOW+3)
    monkeypatch.setattr(f.live, "depth", lambda _: dict(received=NOW+2, bid=.11, ask=.14,
                                                        bid_size=5, ask_size=8))
    d = f.prepare(series,key,f.Sources())
    assert d["category"] == "economics" and max(d["sources"].values()) < d["quotes"][0]["received"]
    assert d["order"]["price"] == .14
    assert d["order"]["side"] == "yes"


def test_news_overlaps_change_forecast_without_changing_the_market():
    m = dict(event_ticker="KXNYTHEAD-26DEC", floor_strike=2, strike_type="greater_or_equal",
             rules_primary="If the number of New York Times front page banner headlines is at least 2 in Dec 2026, then the market resolves to Yes.")
    assert f.headlines(m, "KXNYTHEAD", dict(share=.6), NOW, .3) > .3
    assert f.headlines(m, "KXNYTHEAD", dict(share=.1), NOW, .3) < .3


def test_entertainment_excludes_unmatched_title_and_date():
    m = dict(event_ticker="KXTOPSONG-27JAN09", yes_sub_title="Fiction",
             rules_primary="If Fiction is #1 on the Billboard Hot 100  chart for the Week of Jan 9, 2027, then the market resolves to Yes.")
    model = dict(ranks={"fiction":1},normalizer=5)
    assert f.chart(m, model) == .2
    assert f.chart(m | dict(event_ticker="KXTOPSONG-27JAN02"), model) is None
    assert f.chart(m, model | dict(ranks={})) is None
