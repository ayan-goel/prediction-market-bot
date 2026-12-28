from edge.catalog import basket_result, verdict, screen
from edge.execution import stats


def test_cross_is_conditional_and_charges_every_leg():
    row = dict(
        strategy="x",
        cluster="e",
        id="xy",
        entry_us="100",
        exit_us="12000000",
        pnl=".20",
        capital="4.8",
        units="5",
        fees=".10",
        legs="+0,-1",
        stress1s="1",
        min_depth="5",
    )
    out = basket_result([row])
    assert out["peak"] == 4.8 and out["hit"] == 1
    assert abs(out["stress"] - 0.1) < 1e-8
    assert out["units"] == 10
    assert not screen(out, out, 150)


def test_open_risk_is_a_veto():
    x = dict(
        stats([], 1),
        trades=100,
        closed=100,
        net=10.0,
        stress=-5.0,
        floor=-2.0,
        clusters=80,
        leave_one_out=-6.0,
        by_event={"a": -5.0},
    )
    assert not screen(x, x, 150)
    assert "open" in verdict(x, x, 150).lower()


def test_corrected_sign_gate():
    data = dict(
        closed=50,
        clusters=12,
        net=2.0,
        stress=1.0,
        leave_one_out=0.8,
        by_event={i: 1 for i in range(12)},
    )
    assert screen(data, data, 100)
    assert not screen(data, data, 300)


def test_ranking_excludes_unclosed_from_profitable_rows(tmp_path):
    from edge.catalog import index

    items = []
    for name, net, closed in [("missing", 0, 0), ("loser", -5, 3), ("winner", 2, 4)]:
        items.append(
            dict(
                strategy=name,
                period="holdout",
                round=1,
                net=net,
                closed=closed,
                trades=5,
                hit=0.25,
                drawdown=2,
                peak=10,
                kind="paper",
                verdict="Test",
                fees=0.1,
            )
        )
    index(tmp_path, items)
    s = (tmp_path / "ranked.md").read_text()
    assert s.index("ideas/winner") < s.index("ideas/loser") < s.index("ideas/missing")
