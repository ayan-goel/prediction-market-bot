from edge.validation import validate
from edge.catalog import table
from edge.execution import stats
import json


def test_confirmation_excludes_archived_inputs(tmp_path):
    out = tmp_path / "forward"
    root = tmp_path / "paper"
    root.mkdir()
    (out / "baskets").mkdir(parents=True)
    (out / "trials").mkdir()
    (tmp_path / "live").mkdir()
    (tmp_path / "live/markets.jsonl").write_text("")
    (root / "ledger.tsv").write_text(
        "strategy\tkind\tperiod\nfavorite\tpaper\tholdout\nprice\thistory\tholdout\nplay\treconstructed\tholdout\nlogic_x\tconditional\tholdout\n"
    )
    (out / "trials/results.json").write_text(
        json.dumps({"favorite": dict(stats([], 1), attempts=0)})
    )
    (out / "lead.json").write_text("{}")
    (out / "baskets/summary.tsv").write_text("strategy\tnet5_episodes\nlogic_x\t0\n")
    (out / "baskets/trades.tsv").write_text("strategy\n")
    (out / "horizons.tsv").write_text("symbol\tn\nBTC\t0\n")
    for k in ("K", "P"):
        (out / f"{k}.tsv").write_text("")
    validate(tmp_path, root)
    assert [r["strategy"] for r in table(root / "confirmation.tsv")] == [
        "favorite",
        "logic_x",
    ]
