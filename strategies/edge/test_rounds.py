from edge.rounds import next_round, sign_test
from edge.runner import SPECS
import pytest


def test_multiplicity():
    assert sign_test([1.0] * 10, 1) == pytest.approx(2**-10)
    assert sign_test([1.0] * 10, 120) > 0.05
    assert sign_test([], 200) == 1
    assert sign_test([-1] * 20, 200) == 1


def test_train_only_rules():
    rows = {
        "favorite": dict(
            net=2, closed=31, clusters=12, units=155, stress=0.45, floor=1
        ),
        "jump_follow": dict(
            net=-2, closed=1000, clusters=45, units=5000, stress=-52, floor=-2
        ),
    }
    metadata, variants = next_round(rows, SPECS, 2)
    assert len(metadata) == 2
    r = dict(bq=30, aq=25, spread=0.01, buy=1, sell=1, venue="K")
    signals = list(variants(r, [("favorite", 1, "hold"), ("jump_follow", 1, "take")]))
    assert len(signals) == 2 and all("favorite" in v[0] for v in signals)
    assert list(variants(dict(r, bq=2, sell=0), [("favorite", 1, "hold")])) == []
    assert not next_round({}, SPECS, 2)[0]
