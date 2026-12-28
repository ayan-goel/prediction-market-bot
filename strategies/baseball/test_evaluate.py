from dataclasses import replace

import pytest

from baseball.evaluate import paper, evaluate
from baseball.model import Example
from baseball.test_model import game


def test_yes_ask_no_complement_and_exact_debits():
    g = replace(game(33), bid=.59, ask=.60, next_bid=.59, next_ask=.60)
    yes = paper(g, .7)
    no = paper(g, .3)
    assert (yes["side"], yes["price"], yes["fees"], yes["net"]) == ("yes", .6, .084, 1.916)
    assert (no["side"], no["price"], no["fees"], no["net"]) == ("no", .41, .0847, -2.1347)
    assert paper(replace(g, home_runs=1), .3)["net"] == 2.8653
    assert paper(replace(g, rate=.035), .7)["fees"] == .042
    assert paper(g, .6168)["side"] == "pass"


def test_reject_worse_absent_or_crossed_quotes_and_ignore_improvement():
    g = game(31)
    for b, a in ((.49, .52), (.51, .50), (None, .50), (.49, None)):
        r = paper(replace(g, next_bid=b, next_ask=a), .6)
        assert r["side"] == "yes" and not r["filled"] and r["net"] == 0
    assert not paper(replace(g, next_bid=.48), .4)["filled"]
    assert paper(replace(g, next_ask=.50), .6) == paper(g, .6)


def test_paired_scoring_includes_passes_and_rejections():
    class Fixed:
        def predict(self, x):
            return .6 if x.game.game_id == 32 else .5

    rows = [Example(replace(game(i), next_ask=None), (0,)*6) for i in (31, 32)]
    result, ledger = evaluate(Fixed(), rows)
    assert len(ledger) == 2 and result["filled"] == 0 and result["selected"] == 1
    assert result["market_brier"] == .25
    assert result["model_brier"] == pytest.approx(.205)
    assert result["net_interval"] == [0., 0.]
    assert result["brier_delta_interval"] == pytest.approx([-.09, 0])
    assert not result["advance"]
