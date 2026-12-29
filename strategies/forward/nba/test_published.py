import csv
import json
from pathlib import Path

import pytest

from forward.nba.evening import paired, run
from forward.nba.history import NY
from datetime import datetime


def test_holdouts_reproduce_and_all_feature_clocks_precede_decision(tmp_path):
    root=Path(__file__).resolve().parent
    run(root/"games.csv",tmp_path)
    with (tmp_path/"predictions.csv").open() as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==len({r["id"] for r in rows})==578
    for r in rows:
        decision=datetime.strptime(r["day"],"%Y-%m-%d").replace(tzinfo=NY,hour=18).timestamp()
        assert float(r["issued"])<=decision-1200
        assert float(r["created"])<=decision-900
        assert decision-7800<=float(r["early_at"])<=decision-7200
        assert decision-600<=float(r["mid_at"])<=decision
        assert decision<float(r["late_at"])<=float(r["tip"])-60
    expected=json.loads((root/"evaluation.json").read_bytes())
    actual=json.loads((tmp_path/"evaluation.json").read_bytes())
    for block in ("spring","winter","combined"):
        for pair in expected[block]:
            for field,value in expected[block][pair].items():
                assert actual[block][pair][field]==pytest.approx(value,abs=1e-10)


def test_play_by_play_sensitivity_uses_only_pregame_snapshots():
    path=Path(__file__).with_name("jump.csv")
    with path.open() as f:
        rows=[{k: v if k in ("id","day") else float(v) for k,v in r.items()} for r in csv.DictReader(f)]
    assert len(rows)==len({r["id"] for r in rows})==927
    assert all(r["snapshot"]+300 <= r["jump"] for r in rows)
    assert paired(rows,"predicted","spread")["delta"]==pytest.approx(.5953236032)
