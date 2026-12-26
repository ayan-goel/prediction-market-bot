from datetime import date, datetime, timezone
import pytest

from forward import signals as s

NOW = datetime(2026, 12, 26, tzinfo=timezone.utc).timestamp()


def test_bls_uses_complete_consecutive_releases_and_strict_cuts():
    rows = [dict(year="2026", period=f"M{i:02}", value=str(100000 + i*100)) for i in range(11, 0, -1)]
    doc = dict(status="REQUEST_SUCCEEDED", Results={"series":[dict(seriesID="CES0000000001", data=rows)]})
    model = s.bls(doc, "KXPAYROLLS")
    assert model["month"] == "2026-12-01" and model["mean"] == 100000
    assert s.economic(model, "KXPAYROLLS-26DEC", 100000) < .5
    assert s.economic(model, "KXPAYROLLS-27JAN", 100000) is None
    rows.pop(2)
    with pytest.raises(ValueError):
        s.bls(doc, "KXPAYROLLS")


def test_crypto_uses_only_completed_hourly_returns():
    rows = [[NOW-3600*i, 0, 0, 0, 100+i] for i in range(169)]
    vol = s.volatility(rows, NOW)
    rows[0][-1] = 50000
    assert vol == s.volatility(rows, NOW)
    rows.pop(50)
    with pytest.raises(ValueError):
        s.volatility(rows, NOW)


def test_usgs_ignores_future_and_skips_already_reached_levels():
    start = datetime(2026,12,1,tzinfo=timezone.utc).timestamp()
    data = [dict(properties=dict(time=t*1000, mag=m)) for t,m in
            [(start-5000, 8), (start+5000, 7.1), (NOW+9999, 9)]]
    assert s.quake(data, start, NOW+86400, 7, NOW) is None
    assert 0 < s.quake(data, start, NOW+86400, 8, NOW) < .1


def test_nyt_filters_late_and_stale_articles_and_scores_name_matches():
    xml = b'<rss><channel><item><pubDate>Fri, 25 Dec 2026 19:30:00 GMT</pubDate><title>Doug Collins could resign</title></item><item><pubDate>Sun, 27 Dec 2026 12:00:00 GMT</pubDate><title>Doug Collins is out</title></item></channel></rss>'
    items = s.news(xml, NOW)
    assert len(items) == 1
    assert s.pressure(items, "Doug Collins") > s.pressure(items, "Doug Burgum")


def test_starter_status_changes_projection():
    depth = {"depthchart":[{"positions":{k:{"athletes":[dict(id=k, displayName=k)]}
                                     for k in ("pg","sg","sf","pf","c")}}]}
    injuries = [dict(athlete=dict(id="pg"), status="Out", date="2026-12-25T15:00Z")]
    result = s.lineup(depth, injuries, NOW)
    assert len(result["first_unit"]) == 5 and result["burden"] >= 1
    assert s.lineup(depth, [], NOW)["burden"] == 0


def test_song_title_matching_keeps_distinct_titles():
    assert s.title("Last Christmas (Single Version)") == s.title("Last Christmas")
    assert s.title("Last Christmas") != s.title("Christmas")


def test_irrelevant_older_bls_gap_does_not_drop_current_release():
    rows = [dict(year="2026", period=f"M{i:02}", value="100") for i in range(12, 0, -1)]
    rows += [dict(year="2025", period="M12", value="100"), dict(year="2025", period="M11", value="-")]
    doc = dict(status="REQUEST_SUCCEEDED", Results={"series":[dict(seriesID="CUSR0000SA0", data=rows)]})
    assert len(s.bls(doc, "KXCPI")["changes"]) == 12


def test_hourly_gap_is_not_a_multi_hour_return():
    rows = [[NOW-3600*i, 0, 0, 0, 100 if i < 50 else 200] for i in range(180) if i != 50]
    assert s.volatility(rows, NOW) == 0
