from college.fit import features, team_form
from college.hoops import ratings


def test_rest_and_form_ignore_later_boxes():
    prev = dict(day="2025-01-03",margin=5,home="X",away="Y",neutral=False,
                home_stats=[.5,1,30],away_stats=[.4,.5,25],state="NY")
    today = dict(prev, day="2025-01-06", state="GA")
    past = [prev]*6
    r = ratings(past, today["day"])
    initial = features(today, r, team_form(past,today["day"]))
    future = dict(prev, day="2025-01-05", home_stats=[9,99,999])
    assert initial == features(today, r, team_form(past+[future],today["day"]))
    assert initial == features(dict(today,margin=-50),r,team_form(past,today["day"]))


def test_blend_uses_only_opener_and_training_season():
    import pytest
    from college.adjust import blend,learn
    assert blend(.5,.7,0) == .5
    assert abs(blend(.5,.7,1)-.7)<1e-10
    with pytest.raises(ValueError):
        learn([dict(day="2026-01-20",opening=.5,fitted=.8,y=1)])
