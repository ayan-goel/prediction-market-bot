import pytest
from edge.ledger import merge_rows, cohort_p


def test_clock_dependence_and_correction():
    rows = [
        dict(key=str(i), cluster="same", qty=1, pnl=0.25, fee=0.0, price=0.50)
        for i in range(12)
    ]
    assert cohort_p(rows, 1) == 0.5
    for i, r in enumerate(rows):
        r["cluster"] = str(i)
    assert cohort_p(rows, 141) == pytest.approx(141 / 4096)


def test_preserves_training_and_held_out_keys():
    rows = [
        dict(
            strategy="favorite",
            kind="paper",
            period="holdout",
            adjusted_p=".001",
            round=1,
        )
    ]
    confirmation = [
        dict(
            strategy="favorite",
            kind="paper",
            adjusted_p=".01",
            net=0,
            closed=1,
            stress=-0.01,
        )
    ]
    horizons = [
        dict(venue="K", assets="all", strategy="favorite", net=1, closed=1, stress=0.9)
    ]
    got = merge_rows(rows, confirmation, horizons, [])
    assert len(got) == 3 and got[0]["adjusted_p"] == 0.002
    assert got[2]["strategy"] == "quarter_k_all_favorite"
    assert got[2]["adjusted_p"] == 1.0


def test_prospective_pages_are_idempotent(tmp_path):
    from edge.ledger import add_pages

    folder = tmp_path / "ideas"
    folder.mkdir()
    page = folder / "favorite.md"
    page.write_text("# Buy favorites\n")
    row = dict(
        strategy="favorite",
        kind="paper",
        period="prospective",
        closed=2,
        trades=3,
        net=-0.25,
        fees=0.02,
        drawdown=0.25,
        hit=0.5,
        peak=2.2,
        annual=-3.0,
        stress=-4.0,
    )
    add_pages(tmp_path, [row])
    add_pages(tmp_path, [row])
    assert page.read_text().count("## Prospective check") == 1
    assert "−$0.25" in page.read_text()
