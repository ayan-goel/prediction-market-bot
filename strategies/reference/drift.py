"""Closing prices are a benchmark only. They are never available to earlier signals."""

import csv
from pathlib import Path
from statistics import mean


def gap(early,late,reference):
    return abs(early-reference)-abs(late-reference)


if __name__ == "__main__":
    for file in ("quotes", "college"):
        with (Path(__file__).resolve().parents[2]/f"reports/slow/{file}.csv").open() as f:
            changes = [gap((float(r["bid"])+float(r["ask"]))/2, float(r["late_mid"]),
                           float(r["reference"])) for r in csv.DictReader(f)
                       if r["reference"] and r["late_mid"]]
        print(file,len(changes),mean(changes),sum(v>0 for v in changes))
