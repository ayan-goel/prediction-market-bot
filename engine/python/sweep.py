"""Run the same C++ portfolio engine over a fixed tape on a parameter grid."""

import argparse
import itertools
import os
import shutil
import subprocess
from pathlib import Path
from analysis import table, totals, write_rows


def run(binary, capture, output, latencies, edges, skews):
    output.mkdir()
    # Serial replay keeps memory bounded on a broad daily universe. The offline process
    # has no reason to inherit the market-data credentials or link a network client.
    env = {k: v for k, v in os.environ.items() if not k.startswith("KALSHI_")}
    rows = []
    for n, (latency, edge, skew) in enumerate(
        itertools.product(latencies, edges, skews)
    ):
        folder = output / f"run-{n}"
        subprocess.run(
            [binary, capture, folder, str(latency), str(edge), str(skew)],
            env=env,
            check=True,
        )
        shutil.copyfile(capture / "markets.jsonl", folder / "markets.jsonl")
        summary = totals(table(folder / "stats.tsv"))
        rows.append(
            dict(run=n, latency_ms=latency, edge_c=edge, skew_c=skew, **summary)
        )
        write_rows(output / "results.tsv", rows)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("binary", type=Path)
    parser.add_argument("capture", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--latency-ms", type=int, nargs="+", default=[250, 500])
    parser.add_argument("--edge-c", type=float, nargs="+", default=[0.25])
    parser.add_argument("--skew-c", type=float, nargs="+", default=[0.2])
    args = parser.parse_args()
    run(
        args.binary,
        args.capture,
        args.output,
        args.latency_ms,
        args.edge_c,
        args.skew_c,
    )
