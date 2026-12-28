from public_results import kalshi_result, poly_result


def test_only_final_and_matching():
    row = dict(
        ticker="ABC",
        status="finalized",
        result="yes",
        settlement_value_dollars="1.0000",
        settlement_ts="2026-12-18T20:00:00Z",
    )
    assert kalshi_result("K:ABC", row)[1] == 1
    assert not kalshi_result("K:other", row)
    assert not kalshi_result("K:ABC", dict(row, status="closed"))
    assert not kalshi_result("K:ABC", dict(row, result="no"))
    assert not kalshi_result("K:ABC", dict(row, result="scalar"))
    assert not kalshi_result("K:ABC", dict(row, settlement_ts=None))


def test_poly_token_and_winner():
    gamma = dict(
        closed=True,
        automaticallyResolved=True,
        closedTime="2026-12-18T20:00:00Z",
        conditionId="0x123",
    )
    book = dict(
        closed=True,
        condition_id="0x123",
        tokens=[
            dict(token_id="42", price=0, winner=False),
            dict(token_id="43", price=1, winner=True),
        ],
    )
    assert poly_result("P:42", gamma, book)[1] == 0
    assert not poly_result("P:44", gamma, book)
    assert not poly_result("P:42", dict(gamma, automaticallyResolved=False), book)
    assert not poly_result("P:42", gamma, dict(book, condition_id="0x456"))
    book["tokens"][0]["winner"] = True
    assert not poly_result("P:42", gamma, book)


def test_settlement_replay_equivalence(tmp_path):
    import gzip
    import json
    import os
    import csv
    import subprocess
    import pytest

    if "SIMULATE" not in os.environ:
        pytest.skip("set SIMULATE to native simulator")
    market = dict(id="K:A", label="A", main=True, expiry=100000, minimum=1, maker=0)
    (tmp_path / "markets.jsonl").write_text(json.dumps(market) + "\n")
    receipts = tmp_path / "verified.tsv"
    receipts.write_text(
        "K:A\t182000000\t1\thttps://external-api.kalshi.com/trade-api/v2/markets/A\n"
    )
    for source in ["live", "historical"]:
        with gzip.open(tmp_path / "events.tsv.gz", "wt") as tape:
            tape.write("1000000\t0\tS\t0\t400000\t1000000\t-600000\t1000000\n")
            for i in range(2, 182):
                t = i * 1000000
                if i == 180:
                    tape.write(f"{t}\t0\tS\t0\t400000\t1000000\t-600000\t1000000\n")
                tape.write(f"{t}\t0\tT\t{t}\t-400000\t1000000\n")
            tape.write(
                "181500000\t0\tT\t181500000\t-400000\t6000000\n181600000\t0\tG\t0\n"
            )
            if source == "live":
                tape.write("182200000\t0\tY\t182000000\n")
            tape.write("183000000\t0\tE\t0\n")
        args = ["--outcomes", receipts] if source == "historical" else []
        subprocess.run(
            [os.environ["SIMULATE"], tmp_path, tmp_path / source, *args], check=True
        )
        with (tmp_path / source / "stats.tsv").open() as f:
            stats = next(csv.DictReader(f, delimiter="\t"))
        assert (
            float(stats["pnl"]) == 3
            and float(stats["position"]) == 0
            and int(stats["outcome"]) == 1
        )
