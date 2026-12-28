from dataclasses import replace
from datetime import datetime, timedelta

import numpy as np
import pytest

from baseball.archive import EASTERN
from baseball.model import CUTOFF, Example, examples, fit, split
from baseball.sample import Game


def game(i):
    start = datetime(2026, 7, 1, 13, tzinfo=EASTERN) + timedelta(days=i)
    t = int(start.timestamp())
    return Game(i, f"game-{i}", str(start.date()), t, t + 1800, t + 12000,
                "SEA", "PHI", 5, 2, .07, .49, .51, .49, .51)


def test_ten_prior_finals_required_and_current_outcome_hidden():
    games = [game(i) for i in range(11)]
    x, = examples(reversed(games))
    assert x.features == (1, 3, -3, 1, 3, -3)
    games[-1] = replace(games[-1], home_runs=0, next_ask=None)
    y, = examples(games)
    assert x.features == y.features and x.game.outcome != y.game.outcome
    games[0] = replace(games[0], settlement=games[-1].decision)
    assert not examples(games)


def test_same_day_final_does_not_leak_into_doubleheader():
    games = [game(i) for i in range(11)]
    games[-1] = replace(games[-1], day=games[-2].day)
    assert not examples(games)


def test_bad_quote_can_still_supply_history():
    games = [game(i) for i in range(12)]
    games[-2] = replace(games[-2], bid=.51)
    x, = examples(games)
    assert x.game == games[-1]


def test_cutoff_excludes_pending_labels_and_fit_rejects_holdout():
    early = Example(game(28), (0,) * 6)
    pending = replace(early, game=replace(game(30), settlement=CUTOFF))
    later = replace(early, game=game(31))
    assert split([early, pending, later]) == ([early], [later])
    with pytest.raises(ValueError):
        fit([early, later])
    with pytest.raises(ValueError):
        fit([pending])


def test_balanced_neutral_data_preserves_offset_and_ridge_shrinks():
    win = Example(game(1), (0,) * 6)
    loss = replace(win, game=replace(game(2), home_runs=0))
    other = replace(win, game=replace(game(31), bid=.69, ask=.71))
    assert fit([win, loss]).predict(other) == pytest.approx(.70)
    assert .70 < fit([win]).predict(other) < .71


def test_sign_and_scale_of_learnt_correction():
    rows = [Example(replace(game(i), home_runs=5 if i % 2 else 0), (i % 2,)*6)
            for i in range(30)]
    model = fit(rows)
    assert model.predict(rows[1]) > .5 > model.predict(rows[0])
    assert np.isfinite(model.weights).all()


def test_duplicate_ticker_cannot_double_count_the_same_contract():
    with pytest.raises(ValueError):
        examples([game(0), replace(game(1), ticker="game-0")])


def test_both_form_windows_drop_old_results():
    games = [game(i) for i in range(42)]
    games[0] = replace(games[0], home_runs=99)
    games[30] = replace(games[30], home_runs=1)
    x = examples(games)[-1]
    assert x.features == pytest.approx((1, 3, -3, .95, 2.9, -2.9))
