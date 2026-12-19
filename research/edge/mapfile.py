"""Combine checked basket definitions and add per-book data quality diagnostics."""

import argparse
import json
from pathlib import Path


def combine(manifest, definitions, output):
    with output.open("x") as out:
        for table in definitions:
            text = table.read_text()
            if text:
                print(text.rstrip("\n"), file=out)
        for i, line in enumerate(manifest.open()):
            m = json.loads(line)
            if m["main"] and m["expiry"] > 0:
                # Both sides here come from one mirrored book. A reported cross is
                # evidence of a possible data issue and is never a trade.
                print(
                    "crossed_book",
                    f"d{i}",
                    f"m{i}",
                    1,
                    m["expiry"] * 1000000,
                    f"+{i},-{i}",
                    sep="\t",
                    file=out,
                )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("manifest", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("definitions", type=Path, nargs="+")
    combine(**vars(p.parse_args()))
