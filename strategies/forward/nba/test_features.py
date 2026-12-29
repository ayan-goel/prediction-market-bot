from datetime import date, datetime
import pytest

from forward.nba.features import bulletin, prior, norm, point, issued_before
from forward.nba.history import NY


def test_report_is_day_and_match_specific():
    day=date(2026,1,15)
    rows=[("01/15/2026","NYK@GSW","New York Knicks","Brunson, Jalen","Out"),
          ("","","","McBride, Miles","Doubtful"),
          ("","","Golden State Warriors","Curry, Stephen","Available"),
          ("01/16/2026","NYK@MIL","New York Knicks","Brunson, Jalen","Available")]
    reports=bulletin(rows,day)
    assert reports["NYK@GSW"]["New York Knicks"] == {"jalenbrunson":1,"milesmcbride":.8}
    assert "NYK@MIL" not in reports
    assert norm("Nikola Jokić")=="nikolajokic"


def test_do_not_rely_on_pdf_url_clock():
    day=date(2026,1,15)
    ts=lambda h,m: datetime(2026,1,15,h,m,tzinfo=NY)
    assert issued_before(day,ts(17,30),ts(17,31))
    assert not issued_before(day,ts(17,30),ts(17,46))
    assert not issued_before(day,ts(17,41),ts(17,42))


def test_recent_and_stale_prices():
    rows=[dict(end_period_ts=300,yes_bid={"close":".4"},yes_ask={"close":".42"}),
          dict(end_period_ts=601,yes_bid={"close":".2"},yes_ask={"close":".22"})]
    assert point(rows,600)[0] == pytest.approx(.41)
    assert point(rows,1202) is None


def test_rotation_and_rest_omit_same_day_and_future_players():
    game=dict(day=date(2025,12,1),location="BOS",margin=2,
              players={"alpha":(30,1,15),"beta":(10,0,5)})
    earlier=[game]*8
    target=date(2025,12,3)
    a=prior(earlier,target,{"alpha":1},"NY")
    assert a[1]==2 and a[-3:]==[30,1,15]
    assert prior(earlier+[dict(game,day=target,players={})],target,{"alpha":1},"NY")==a


def test_unnamed_roster_placeholders_are_skipped_only_when_unused():
    from forward.nba.features import add_player
    players = {}
    add_player(players,None,None,False,0)
    assert not players
    with pytest.raises(ValueError):
        add_player(players,None,25,True,4)
