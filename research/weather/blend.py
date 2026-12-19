"""Extract native NBM daytime highs from archived 06Z NBE station cards."""

import csv
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, time, timedelta
from email.utils import parsedate_to_datetime

import requests

SERIES = {
    "KAUS": "KXHIGHAUS",
    "KDEN": "KXHIGHDEN",
    "KLAX": "KXHIGHLAX",
    "KMDW": "KXHIGHCHI",
    "KMIA": "KXHIGHMIA",
    "KNYC": "KXHIGHNY",
    "KPHL": "KXHIGHPHIL",
}


def maximum(text: str, station: str, day: date) -> int | None:
    # The 18-hour daytime maximum carries the *next* 00Z label.
    label = day + timedelta(days=1)
    weekday = ("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")[label.weekday()]
    lines = text.splitlines()
    highs = set()
    for i, line in enumerate(lines):
        if not line.startswith(f" {station} "):
            continue
        header = line.split()
        if len(header) != 8 or header[2] not in ("V4.3", "V5.0"):
            return None
        if header != [
            station, "NBM", header[2], "NBE", "GUIDANCE",
            f"{day.month}/{day:%d/%Y}", "0600", "UTC",
        ] or i + 4 >= len(lines):
            return None

        dates, utc, lead, txn = lines[i + 1 : i + 5]
        if (
            dates.partition("|")[0].strip() != f"{weekday} {label:%d}"
            or not utc.startswith(" UTC    00  12|")
            or not lead.startswith(" FHR    18  30|")
            or not txn.startswith(" TXN   ")
            or txn[14:15] != "|"
        ):
            return None
        # A blank or -99 must never shift the following overnight low into the high.
        field = txn[7:10].strip()
        # Reject implausible fields outside 0–150°F for these cities in May–July.
        if not field.isdecimal() or int(field) > 150:
            return None
        highs.add(int(field))

    # Some releases repeat KDEN. Conflicting cards cannot identify a unique high.
    return highs.pop() if len(highs) == 1 else None


def forecast(text: str, station: str, day: date, modified: datetime):
    issued = datetime.combine(day, time(6), UTC)
    available = issued + timedelta(hours=4)
    # Require the archived object at least 15 minutes before 10Z, three hours
    # ahead of even the earliest 09:00 local decision in this panel (13Z).
    if not issued <= modified <= available - timedelta(minutes=15):
        return None
    high = maximum(text, station, day)
    if high is None:
        return None
    return (
        SERIES[station], day.isoformat(), "nbm",
        int(issued.timestamp()), int(available.timestamp()), high,
    )


# Approximate byte positions from the May 1, May 5 and July 31 bulletins.
# The May upgrade and June 23 station changes shifted the sorted records.
# These are download hints only. The card must independently match by ID and date.
OFFSETS = {
    "KAUS": (9120872, 8064274, 8014527),
    "KDEN": (10232500, 9145203, 9095456),
    "KLAX": (12502080, 11345444, 11293451),
    "KMDW": (13063740, 11884685, 11832692),
    "KMIA": (13171854, 11990515, 11938522),
    "KNYC": (13772438, 12571390, 12517151),
    "KPHL": (14335356, 13115927, 13061688),
}


def read_station(session, station, day):
    url = (
        "https://noaa-nbm-grib2-pds.s3.amazonaws.com/"
        f"blend.{day:%Y%m%d}/06/text/blend_nbetx.t06z"
    )
    index = (day >= date(2026, 5, 5)) + (day >= date(2026, 6, 23))
    center = OFFSETS[station][index]
    # Allow a few neighboring cards for daily line-length changes and duplicates.
    headers = {"Range": f"bytes={center - 12288}-{center + 12287}"}
    result = session.get(url, headers=headers, timeout=30)
    result.raise_for_status()
    if result.status_code != 206:
        raise ValueError(f"Expected a partial bulletin for {day} {station}")
    return result.content.decode("ascii"), parsedate_to_datetime(result.headers["Last-Modified"])


def collect(day):
    rows = []
    with requests.Session() as session:
        session.mount("https://", requests.adapters.HTTPAdapter(max_retries=3))
        for station in SERIES:
            text, modified = read_station(session, station, day)
            row = forecast(text, station, day, modified)
            print(day, station, modified.isoformat(), "ok" if row else "skip", file=sys.stderr)
            if row:
                rows.append(row)
    return rows


def main():
    start, end = date(2026, 5, 1), date(2026, 7, 31)
    days = (start + timedelta(days=i) for i in range((end - start).days + 1))
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(["series", "day", "source", "issued", "available", "forecast"])
    with ThreadPoolExecutor(max_workers=4) as pool:
        for rows in pool.map(collect, days):
            writer.writerows(rows)


if __name__ == "__main__":
    main()
