from subset import include, subset
from analysis import events
import gzip
import json
import os
from pathlib import Path
import pytest
import subprocess


def test_include():
    assert include(dict(main=True, id="K:KXNBASPREAD-26DEC18HOUMEM-MEM4"))
    assert include(
        dict(
            main=True,
            id="P:123",
            label="nba-hou-mem-2026-12-18-spread-home-3pt5 / Grizzlies",
        )
    )
    assert not include(
        dict(main=True, id="P:123", label="nba-hou-mem-2026-12-18-player-prop / Yes")
    )
    assert not include(dict(main=False, id="K:KXFEDDECISION-27JAN-H25"))


def test_reindex(tmp_path):
    if "THIN" not in os.environ:
        pytest.skip("set THIN to the compiled thin executable")
    exe = Path(os.environ["THIN"])
    with (tmp_path / "markets.jsonl").open("w") as out:
        for key in ("K:A", "K:KXCPI-26DEC-T0.0"):
            print(json.dumps(dict(id=key, main=True)), file=out)
    for end in (True, False):
        with gzip.open(tmp_path / "events.tsv.gz", "wt") as out:
            out.write("1\t0\tG\t0\n2\t1\tS\t0\t300000\t12000000\n")
            if end:
                out.write("3\t0\tE\t0\n")
        target = tmp_path / str(end)
        if end:
            subset(tmp_path, target, exe, 0)
            assert list(events(target)) == [(2, 0, "S", 0, [(300000, 12000000)])]
        else:
            with pytest.raises(subprocess.CalledProcessError):
                subset(tmp_path, target, exe, 0)
