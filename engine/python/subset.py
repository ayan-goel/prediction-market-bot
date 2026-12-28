"""Choose potential reference matches before streaming a smaller, reindexed tape."""

import json
from pathlib import Path
import re
import argparse
import subprocess


def include(row):
    if not row["main"]:
        return False
    if row["id"].startswith("K:"):
        return bool(
            re.match(
                r"K:KX(?:(?:NBA|NHL)(?:GAME|SPREAD|TOTAL)-26DEC18|FEDDECISION-27JAN-|CPI-26DEC-|WTI-26DEC2118-|10YRRATEEVENT-22DEC260845-|HIGHNY-26DEC19-)",
                row["id"],
            )
        )
    return bool(
        re.fullmatch(
            r"(?:nba|nhl)-[a-z0-9]+-[a-z0-9]+-2026-12-18(?:-total-\d+pt5|-spread-(?:away|home)-\d+pt5)? / .+",
            row["label"],
        )
    )


def subset(root, output, exe, follow):
    output.mkdir()
    with (
        (root / "markets.jsonl").open() as src,
        (output / "markets.jsonl").open("w") as dest,
        (output / "indices").open("w") as indices,
    ):
        for i, line in enumerate(src):
            if include(json.loads(line)):
                dest.write(line)
                print(i, file=indices)
    subprocess.run(
        [
            exe,
            root / "events.tsv.gz",
            output / "events.tsv.gz",
            output / "indices",
            str(follow),
        ],
        check=True,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("exe", type=Path)
    p.add_argument(
        "--follow", type=int, default=0, help="UTC Unix deadline for a growing file"
    )
    subset(**vars(p.parse_args()))
