from datetime import date, datetime
from decimal import Decimal as D

import pytest

from partial.sources import gas, weekly, movie, asof, Reading, decision


def test_end_of_day_gas_and_movie_clocks_are_eastern():
    assert decision("KXRT",date(2026,12,28))==datetime.fromisoformat("2026-12-28T14:00Z").timestamp()
    assert decision("KXAAAGASD",date(2026,12,28))==datetime.fromisoformat("2026-12-29T00:00Z").timestamp()


def test_asof_never_uses_pending_value_or_retroactive_release():
    assert asof(Reading(D(5),37),37) is None
    assert asof(Reading(D(5),36),37)==5
    assert asof(None,37) is None


def test_rt_explicit_score_only():
    assert movie("On [[Rotten Tomatoes]], 81% of 90 critics' reviews are positive.")==(81,90)
    assert movie("On [[Rotten Tomatoes]], 81% of 20 critics' reviews are positive.") is None
    assert movie("On Rotten Tomatoes, {{RT data}} gives 81% audience approval.") is None


def test_gas_and_weekly_use_only_available_history():
    import datetime as dt
    day=date(2026,12,27)
    data={day-dt.timedelta(days=i):Reading(D("3.40")+i*D(".01"),1) for i in range(30)}
    assert gas(day,data,2)["mean"]==pytest.approx(3.40)
    data[day-dt.timedelta(days=1)]=Reading(D("3.40"),3)
    assert gas(day,data,2) is None
    counts={day-dt.timedelta(days=i):Reading(D(2500000),1) for i in range(35)}
    counts[day]=Reading(D(9000000),4)
    assert weekly(day,counts,2)["mean"]==2500000
    counts[day-dt.timedelta(days=1)]=Reading(D(2200000),4)
    counts[day-dt.timedelta(days=2)]=Reading(D(2200000),4)
    assert weekly(day,counts,2) is None


def test_literal_rt_template_parameters_are_vintage_data():
    assert movie("{{RT prose|44|5.5|75|Words}}") == (44,75)
    assert movie("{{Rotten Tomatoes prose|42|5.6|26|ref=y}}") is None
    assert movie("{{RT prose|{{from Wikidata}}|5.5|75}}") is None
