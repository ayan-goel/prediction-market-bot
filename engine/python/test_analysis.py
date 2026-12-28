import gzip
import pytest
from analysis import events, evaluate, totals, metrics


def example():
    row = dict(
        id="K:A",
        seconds=3600,
        eligible=300,
        spread=0.04,
        depth=20,
        trades=60,
        volume=200,
        gaps=0,
        books=1,
        position=-1,
        cash=0.55,
        fees=0.01,
        pnl=0.04,
        fills=1,
        filled=1,
        quotes=5,
        changes=44,
    )
    for source in ["proxy", "fill"]:
        for h in [1, 10, 60]:
            row[f"{source}{h}_n"] = 40
            row[f"{source}{h}_move"] = -0.4
            row[f"{source}{h}_net"] = 0.3
    return row


def test_metrics():
    row = example()
    result = evaluate(row)
    assert result["score"] > 0
    assert result["move60_c"] == pytest.approx(-1)
    assert result["net60_c"] == pytest.approx(0.75)
    assert result["trades_h"] == 60
    assert evaluate(dict(row, eligible=5))["score"] is None
    assert evaluate(dict(row, proxy60_n=0))["net60_c"] is None
    assert evaluate(dict(row, proxy60_net=-0.4))["score"] < 0
    assert metrics(row, "fill", 60)[0] == -1


def test_no_double_deduction():
    values = totals([example(), dict(example(), position=1)])
    assert values["pnl"] == 0.08 and values["fees"] == 0.02
    assert values["gross_position"] == 2


def test_events(tmp_path):
    f = tmp_path / "events.tsv.gz"
    with gzip.open(f, "wt") as out:
        out.write("1\t0\tS\t0\t500000\t1\t-510000\t5\n2\t0\tE\t0\n")
    assert list(events(tmp_path)) == [(1, 0, "S", 0, [(500000, 1), (-510000, 5)])]
    with gzip.open(f, "wt") as out:
        out.write("1\t0\tG\t0\n")
    with pytest.raises(ValueError):
        list(events(tmp_path))
