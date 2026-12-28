"""Receipt-time replay fixtures. COMBOS can point to an already built scanner."""

import csv
import gzip
import json
import os
from pathlib import Path
import subprocess

import pytest


@pytest.fixture(scope="session")
def binary(tmp_path_factory):
    if os.environ.get("COMBOS"):
        return Path(os.environ["COMBOS"]).resolve()
    root = Path(__file__).resolve().parents[2]
    output = tmp_path_factory.mktemp("scanner") / "combos"
    subprocess.run(
        ["g++", "-std=c++20", "-Isrc", "research/edge/combos.cpp", "-lz", "-o", output],
        cwd=root,
        check=True,
    )
    return output


PAIR = "pair\tp\tsports\t1\t90000000\t-0,+1\n"
START = [
    "0\t0\tS\t0\t600000\t10000000\t-700000\t1000000",
    "0\t1\tS\t0\t300000\t1000000\t-400000\t6000000",
]


def run(binary, tmp_path, events, mapping=PAIR, *, specs=None, fail=False):
    specs = specs or [{}, {}, {}]
    with (tmp_path / "markets.jsonl").open("w") as manifest:
        for i, overrides in enumerate(specs):
            spec = dict(
                id=("K:" if i == 0 else "P:") + str(i),
                expiry=90,
                minimum=5,
                taker=0.07 if i == 0 else 0.05,
                main=True,
            )
            print(json.dumps(spec | overrides), file=manifest)
    with gzip.open(tmp_path / "events.tsv.gz", "wt") as tape:
        tape.write("\n".join(events) + "\n")
    path = tmp_path / "map.tsv"
    path.write_text(mapping)
    out = tmp_path / "scan"
    result = subprocess.run(
        [binary, tmp_path, path, out], capture_output=True, text=True
    )
    if fail:
        assert result.returncode != 0
        assert not (out / "trades.tsv").exists()
        return
    assert result.returncode == 0, result.stderr

    def rows(name):
        with (out / name).open() as f:
            return list(csv.DictReader(f, delimiter="\t"))

    return {r["strategy"]: r for r in rows("summary.tsv")}, rows("trades.tsv")


def test_fees_depth_duration_and_locked_capital(binary, tmp_path):
    summaries, trades = run(
        binary,
        tmp_path,
        [
            *START,
            "100000\t0\tD\t0\t600000\t-5000000",
            "250000\t1\tU\t0\t-399991\t8000000",
            "1000000\t1\tG\t0",
            "1200000\t0\tE\t0",
        ],
        specs=[{}, {"expiry": 100}],
    )
    r = summaries["pair"]
    assert (
        r["observed"] == r["tested"] == r["gross_episodes"] == r["net5_episodes"] == "1"
    )
    assert r["net5_us"] == r["gross_max_us"] == "1000000"
    assert float(r["gross_max_margin"]) == pytest.approx(0.200009)
    assert float(r["net5_max_depth"]) == 6
    (trade,) = trades
    assert trade["id"] == "p" and trade["cluster"] == "sports"
    assert trade["entry_us"] == "250000" and trade["exit_us"] == "100000000"
    assert trade["units"] == trade["min_depth"] == "5"
    assert trade["stress1s"] == "0"
    assert float(trade["fees"]) == pytest.approx(0.144)
    assert float(trade["capital"]) == pytest.approx(4.143955)
    assert float(trade["pnl"]) == pytest.approx(0.856045)


def test_one_leg_worsens_even_though_total_improves(binary, tmp_path):
    summaries, trades = run(
        binary,
        tmp_path,
        [
            *START,
            "250000\t0\tU\t0\t650000\t10000000",
            "250000\t1\tU\t0\t-400000\t0\t-410000\t5000000",
            "1000000\t0\tE\t0",
        ],
    )
    assert not trades
    r = summaries["pair"]
    assert r["net5_episodes"] == r["partial250"] == r["partial1s"] == "1"
    assert r["survive250"] == r["survive1s"] == "0"


def test_gap_and_depth_reset_pending_orders_even_at_same_receipt(binary, tmp_path):
    summaries, trades = run(
        binary,
        tmp_path,
        [
            *START,
            "100000\t1\tG\t0",
            START[1].replace("0\t1", "100000\t1", 1),
            "250000\t0\tD\t0\t600000\t-6000000",
            "300000\t0\tD\t0\t600000\t1000000",
            "700000\t0\tE\t0",
        ],
    )
    r = summaries["pair"]
    assert r["gross_episodes"] == "2" and r["net5_episodes"] == "3"
    assert r["net5_us"] == "650000"
    assert r["survive250"] == r["censored1s"] == "1"
    (trade,) = trades
    assert trade["entry_us"] == "550000" and trade["stress1s"] == ""


def test_staleness_and_expiry_bound_intervals_without_further_updates(binary, tmp_path):
    summaries, trades = run(
        binary,
        tmp_path,
        [*START, "29999999\t1\tT\t0\t400000\t9000000", "60000000\t0\tE\t0"],
        PAIR
        + PAIR.replace("pair", "early")
        .replace("90000000", "250000")
        .replace("p\t", "q\t"),
    )
    assert summaries["pair"]["net5_us"] == "30000001"
    assert summaries["early"]["net5_us"] == "250000"
    (trade,) = trades
    assert trade["stress1s"] == "1"


def test_diagnostics_and_same_timestamp_updates(binary, tmp_path):
    summaries, trades = run(
        binary,
        tmp_path,
        [
            *START,
            "0\t0\tU\t0\t-500000\t5000000",
            "1200000\t0\tX\t0",
            "2000000\t0\tE\t0",
        ],
        PAIR + "cross\tx\ta\t1\t90000000\t+0,-0\n",
    )
    assert summaries["pair"]["observed"] == "0"
    assert summaries["cross"]["gross_us"] == "1200000"
    assert summaries["cross"]["survive1s"] == "1"
    assert not trades


def test_leg_conflict_and_duplicate_mapping(binary, tmp_path):
    summaries, trades = run(
        binary,
        tmp_path,
        [*START, START[1].replace("0\t1", "0\t2", 1), "1500000\t0\tE\t0"],
        PAIR
        + PAIR.replace("p\t", "q\t").replace("+1", "+2")
        + PAIR.replace("p\t", "r\t").replace("-0,+1", "+1,-0"),
    )
    assert summaries["pair"]["tested"] == summaries["pair"]["survive250"] == "2"
    assert summaries["pair"]["conflicts"] == "1"
    assert [t["id"] for t in trades] == ["p"]


@pytest.mark.parametrize("overrides", [{"taker": None}, {"minimum": 6}, {"expiry": 0}])
def test_missing_metadata_never_trades(binary, tmp_path, overrides):
    summaries, trades = run(
        binary, tmp_path, START + ["1500000\t0\tE\t0"], specs=[{}, overrides]
    )
    assert summaries["pair"]["net5_episodes"] == "0" and not trades


@pytest.mark.parametrize(
    "end",
    [
        [],
        ["100\t0\tG\t0", "90\t0\tE\t0"],
        ["100\t0\tD\t0\t600000\t-11000000", "120\t0\tE\t0"],
    ],
)
def test_rejects_incomplete_or_corrupt_tape(binary, tmp_path, end):
    run(binary, tmp_path, START + end, fail=True)


def test_three_way_rounding_and_unmatched_cost(binary, tmp_path):
    # K rounds the $2.000005 outlay and $0.084001 fee together to $2.0841.
    # P rounds the model fee of $0.000005 on the last leg to $0.00001.
    events = [
        "0\t0\tS\t0\t300000\t6000000\t-400001\t6000000",
        "0\t1\tS\t0\t200000\t6000000\t-300000\t6000000",
        "0\t2\tS\t0\t100000\t6000000\t-200000\t6000000",
        "1000000\t0\tE\t0",
    ]
    _, trades = run(
        binary,
        tmp_path,
        events,
        "all_yes\ty\tthree\t1\t90000000\t+0,+1,+2\n",
        specs=[{}, {}, {"taker": 0.00000625}],
    )
    (trade,) = trades
    assert float(trade["fees"]) == pytest.approx(0.136605)
    assert float(trade["capital"]) == pytest.approx(4.63661)
    assert float(trade["max_unmatched_cost"]) == pytest.approx(3.6366)
    assert float(trade["pnl"]) == pytest.approx(0.36339)


def test_raw_only_then_unfinished_signal(binary, tmp_path):
    events = [
        START[0],
        START[1].replace("-400000", "-590000"),
        "400000\t1\tU\t0\t-400000\t5000000",
        "500000\t0\tE\t0",
    ]
    summaries, trades = run(binary, tmp_path, events)
    r = summaries["pair"]
    assert r["gross5_us"] == "500000" and r["net5_us"] == "100000"
    assert r["net5_censored"] == r["censored250"] == r["censored1s"] == "1"
    assert not trades


@pytest.mark.parametrize("kind", ["Y", "N"])
def test_settlement_is_terminal_even_after_resnapshot(binary, tmp_path, kind):
    events = [
        *START,
        f"250000\t1\t{kind}\t240000",
        START[1].replace("0\t1", "300000\t1", 1),
        "2000000\t0\tE\t0",
    ]
    summaries, trades = run(binary, tmp_path, events)
    assert summaries["pair"]["gross_us"] == "250000" and not trades


def test_freshness_reschedules_without_reusing_filled_setup(binary, tmp_path):
    events = [
        *START,
        "20000000\t1\tU\t0\t100000\t1000000",
        "30000000\t0\tD\t0\t100000\t1000000",
        "51000000\t1\tU\t0\t100000\t0",
        "55000000\t0\tE\t0",
    ]
    summaries, trades = run(binary, tmp_path, events)
    r = summaries["pair"]
    assert r["net5_us"] == "54000001"
    assert r["net5_episodes"] == r["survive1s"] == "2"
    assert len(trades) == 1


@pytest.mark.parametrize("legs", ["-0,-0", "+0,-0,+1", "0,+1", "+0,+3", "+0,--0"])
def test_bad_mapping(binary, tmp_path, legs):
    run(
        binary,
        tmp_path,
        START + ["1000000\t0\tE\t0"],
        PAIR.replace("-0,+1", legs),
        fail=True,
    )


def test_long_snapshot_and_unrelated_rows(binary, tmp_path):
    events = [
        START[0] + "".join(f"\t{i}\t6000000" for i in range(1, 7000)),
        START[1],
        "100000\t2\tG\t0",
        "250000\t2\tS\t0",
        "500000\t0\tE\t0",
    ]
    _, trades = run(binary, tmp_path, events)
    assert trades[0]["entry_us"] == "250000"


def test_reviewed_game_cutoff_beats_gamma_scheduled_start_only_for_cross(
    binary, tmp_path
):
    mapping = "cross_game_k\tp\tfixture\t1\t91000000\t-0,+1\n" + PAIR
    events = [s.replace("0\t", "2000000\t", 1) for s in START] + ["3500000\t0\tE\t0"]
    s, rows = run(binary, tmp_path, events, mapping, specs=[{}, {"expiry": 1}, {}])
    assert s["cross_game_k"]["observed"] == "1"
    assert s["pair"]["observed"] == "0"
    assert [r["strategy"] for r in rows] == ["cross_game_k"]
