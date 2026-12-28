import os
import subprocess
import gzip
import pytest
from analysis import events


def test_split_only_carries_visible_levels(tmp_path):
    if "SPLIT" not in os.environ:
        pytest.skip("set SPLIT to the replay splitter")
    (tmp_path / "markets.jsonl").write_text("{}\n{}\n")
    with gzip.open(tmp_path / "events.tsv.gz", "wt") as f:
        f.write(
            "1\t0\tS\t0\t100000\t1000\n2\t0\tD\t0\t100000\t-400\n3\t1\tS\t0\t400000\t500\n4\t1\tG\t0\n5\t0\tT\t4\t100000\t10\n7\t0\tE\t0\n"
        )
    subprocess.run(
        [os.environ["SPLIT"], tmp_path, tmp_path / "early", tmp_path / "late", "5"],
        check=True,
    )
    assert len(list(events(tmp_path / "early"))) == 4
    assert list(events(tmp_path / "late")) == [
        (5, 0, "S", 0, [(100000, 600)]),
        (5, 0, "T", 4, [(100000, 10)]),
    ]
