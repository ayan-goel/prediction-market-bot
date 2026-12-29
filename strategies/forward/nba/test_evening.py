import pytest
from forward.nba.evening import correct, margin_fit, paired, split


def game(day, y=1):
    return dict(day=day, mid=.6, early=.55, late=.62, dk=.59, margin=y, margin_form=0.,
                rest=0., travel=1., missing_minutes=0.,missing_starts=0.,missing_points=0.)


def test_holdout_outputs_never_change_the_predictions():
    train = [game("2026-01-02",10),game("2026-02-03",-2)]
    future = game("2026-03-12")
    different = dict(future,margin=-10,late=.15,dk=.2)
    assert correct(train,[future],True)==correct(train,[different],True)
    with pytest.raises(ValueError):
        correct(train+[future],[different],True)
    with pytest.raises(ValueError):
        margin_fit(train,[future])


def test_partial_pairs_and_unknown_kalshi_quotes_are_excluded():
    rows = [game("2026-03-23"),game("2026-11-18"),game("2026-01-19"),
            dict(game("2026-02-12"),mid=None),game("2026-04-13")]
    train, a,b = split(rows)
    assert [len(x) for x in (train,a,b)]==[1,1,1]
    a[0]["dk"]=None
    assert paired(a+b,"mid","dk")["games"]==1
