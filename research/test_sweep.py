import gzip
import json
from pathlib import Path
from analysis import fills
from sweep import run


def test_replay_latency(tmp_path):
    import os
    import pytest

    if "SIMULATE" not in os.environ:
        pytest.skip("Set SIMULATE to the compiled C++ replay executable")
    spec = dict(
        id="K:test", label="test", expiry=1000000, minimum=1, maker=0.0175, main=True
    )
    (tmp_path / "markets.jsonl").write_text(json.dumps(spec) + "\n")
    # A single resting contract sits ahead. The first five earlier prints warm up the
    # ranking only. The entry can catch the next trade only at the faster setting.
    with gzip.open(tmp_path / "events.tsv.gz", "wt") as tape:

        def event(t, kind, data=""):
            print(f"{t}\t0\t{kind}\t{t}" + data, file=tape)

        event(1000000, "S", "\t470000\t1000000\t-530000\t1000000")
        for s in range(2, 182):
            event(s * 1000000, "T", "\t-470000\t1000000")
        event(181300000, "T", "\t-470000\t6000000")
        event(181900000, "T", "\t530000\t6000000")
        event(250000000, "E")
    out = tmp_path / "grid"
    rows = run(Path(os.environ["SIMULATE"]), tmp_path, out, [250, 500], [0.25], [0.2])
    assert rows[0]["fills"] == 2 and rows[0]["fees"] > 0
    assert rows[1]["fills"] == 1
    assert list(fills(out / "run-0"))[0]["id"] == "K:test"
    assert (out / "results.tsv").is_file()
