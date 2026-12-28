"""Check source GRIB publication timestamps without downloading full global fields."""

from datetime import date, datetime
from pathlib import Path
from xml.etree import ElementTree
import argparse
import csv
import time
from weather.forecasts import fetch, clock, SITES, HOUR, utc


def prefix(day, model):
    if model == "gfs_global":
        return "gfs", f"gfs.{day:%Y%m%d}/00/atmos/gfs.t00z.pgrb2.0p25.f0"
    if model == "gfs_hrrr":
        return "hrrr", f"hrrr.{day:%Y%m%d}/conus/hrrr.t00z.wrfsfcf"
    raise ValueError("unrecognized source model")


def published(keys, day, model, start):
    # Verify every hour in the station's climate day, not just the last valid hour.
    # Out-of-order files or post-issue replacements can otherwise leak later changes.
    _, key = prefix(day, model)
    suffix = ".grib2" if model == "gfs_hrrr" else ""
    stamps = [keys.get(f"{key}{h:02d}{suffix}") for h in range(start, start + 24)]
    if all(t and utc(day) <= t < utc(day) + 8 * HOUR for t in stamps):
        return max(stamps)
    return None


def inventory(cache, day, model):
    bucket, key = prefix(day, model)
    path = cache / f"{bucket}-{day}.xml"
    if not path.exists():
        fetch(
            path,
            f"https://noaa-{bucket}-bdp-pds.s3.amazonaws.com/",
            **{"list-type": "2", "prefix": key},
        )
        time.sleep(0.15)
    if not path.exists():
        return {}
    root = ElementTree.parse(path)
    if root.findtext("{*}IsTruncated") != "false":
        raise ValueError("incomplete inventory")
    return {
        v.findtext("{*}Key"): int(
            datetime.fromisoformat(v.findtext("{*}LastModified")).timestamp()
        )
        for v in root.findall("{*}Contents")
        if int(v.findtext("{*}Size")) > 0
    }


def run(cache, root):
    cache.mkdir(parents=True, exist_ok=True)
    with (root / "grid.tsv").open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    manifests = {}
    with (root / "release.tsv").open("w") as f:
        print("series", "day", "source", "last_modified", "verified", sep="\t", file=f)
        for row in rows:
            day = date.fromisoformat(row["day"])
            model = row["source"]
            series = row["series"]
            start = (clock(day, SITES[series])[0] - utc(day)) // HOUR
            if (day, model) not in manifests:
                manifests[day, model] = inventory(cache, day, model)
            t = published(manifests[day, model], day, model, start)
            print(series, day, model, t or "NA", int(t is not None), sep="\t", file=f)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("cache", type=Path)
    p.add_argument("root", type=Path)
    run(**vars(p.parse_args()))
