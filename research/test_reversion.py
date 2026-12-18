import pytest
from reversion import compare, group_stats

MINUTE = 60000000


def row(i, mid, fair, generation=0):
    return dict(
        us=i * MINUTE,
        id="K:X",
        mid=mid,
        fair=fair,
        source="sport",
        generation=generation,
    )


def test_anchored_reversion():
    values = [
        row(5, 0.40, 0.5),
        row(6, 0.42, 0.39),
        row(10, 0.48, 0.35),
        row(11, 0.44, None, 1),
        row(15, 0.2, None, 1),
    ]
    examples = compare(values)
    assert len(examples) == 2
    assert examples[0]["reduced_300"] == 1 and examples[0][
        "toward_300"
    ] == pytest.approx(8)
    assert examples[0]["toward_60"] == pytest.approx(2)
    assert examples[1]["reduced_60"] is None and examples[1]["reduced_300"] is None
    detail = group_stats(examples)[0]
    assert detail["n"] == 2 and detail["large"] == 2 and detail["valid_300"] == 1
    assert detail["reverted_300"] == 1


def test_overshoot_and_missing():
    values = [row(5, 0.45, 0.5), row(10, 0.7, 0.7), row(15, 0.55, 0.54)]
    rows = compare(values)
    stats = group_stats(rows)[0]
    assert rows[0]["reduced_300"] == 0
    assert stats["n"] == 3 and stats["large"] == 1 and stats["reverted_300"] == 0


def test_cpp_reference_replay(tmp_path):
    import gzip
    import json
    import os
    import subprocess
    from reversion import samples

    if "SIMULATE" not in os.environ:
        pytest.skip("set SIMULATE to the compiled simulator")
    spec = dict(id="K:X", label="sample", expiry=1000000, minimum=1, maker=0, main=True)
    (tmp_path / "markets.jsonl").write_text(json.dumps(spec) + "\n")
    with gzip.open(tmp_path / "events.tsv.gz", "wt") as tape:
        tape.write("1000000\t0\tS\t0\t390000\t5000000\t-410000\t5000000\n")
        tape.write("300000001\t0\tS\t0\t430000\t5000000\t-450000\t5000000\n")
        tape.write("601000000\t0\tE\t0\n")
    ref = tmp_path / "fair.tsv"
    ref.write_text("295000000\t359000000\tK:X\t0.5\tsport\t3\n")
    out = tmp_path / "result"
    subprocess.run(
        [os.environ["SIMULATE"], tmp_path, out, "--references", ref], check=True
    )
    rows = compare(samples(out / "midpoints.tsv"))
    assert len(rows) == 1 and rows[0]["mid"] == 0.4
    assert rows[0]["toward_300"] == pytest.approx(4)
