"""Check offline reproduction against the reviewed price and payout extract."""

import csv
import json
from pathlib import Path

import pytest

from baseball.evaluate import run


def test_published_holdout_replays(tmp_path):
    report = Path(__file__).resolve().parents[2] / "reports" / "baseball"
    run(report / "games.tsv", tmp_path)
    saved = json.loads((report / "summary.json").read_text())
    actual = json.loads((tmp_path / "summary.json").read_text())
    assert actual.keys() == saved.keys()
    for key, value in saved.items():
        assert actual[key] == pytest.approx(value, abs=1e-10)

    def decisions(root):
        with (root / "decisions.tsv").open() as file:
            return [(r["ticker"], r["side"], r["filled"], r["net"])
                    for r in csv.DictReader(file, delimiter="\t")]

    assert decisions(tmp_path) == decisions(report)
