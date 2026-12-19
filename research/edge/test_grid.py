import csv, gzip, os, subprocess, json
import pytest


def test_latency_queue_gap(tmp_path):
    if "GRID" not in os.environ:
        pytest.skip("set GRID to the native grid extractor")
    (tmp_path / "markets.jsonl").write_text(json.dumps({"main": True}) + "\n")
    with gzip.open(tmp_path / "events.tsv.gz", "wt") as f:
        f.write("59000000\t0\tS\t0\t400000\t3000000\t-500000\t6000000\n")
        f.write("60050000\t0\tT\t60050000\t-400000\t7000000\n")
        f.write("60400000\t0\tT\t60400000\t-400000\t5000000\n")
        f.write("60600000\t0\tG\t0\n")
        f.write("61000000\t0\tT\t61000000\t-400000\t5000000\n")
        f.write("121000000\t0\tE\t0\n")
    out = tmp_path / "rows.gz"
    subprocess.run([os.environ["GRID"], tmp_path, out], check=True)
    with gzip.open(out, "rt") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    assert len(rows) == 1
    assert rows[0]["us"] == "60000000" and rows[0]["maker_yes"] == "2000000"
    assert rows[0]["bid250"] == "400000" and rows[0]["bid1000"] == "0"
