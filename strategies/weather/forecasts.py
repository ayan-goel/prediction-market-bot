"""Read individual NOAA model cycles and timestamped NWS text bulletins."""

import argparse
import calendar
import csv
from datetime import date, datetime, timedelta, timezone
import json
from math import cos, hypot, isfinite, radians
from pathlib import Path
import re
import time
from typing import NamedTuple
from zipfile import ZipFile
from zoneinfo import ZoneInfo

import requests


class Site(NamedTuple):
    cli: str
    office: str
    name: str
    lat: float
    lon: float
    zone: str


SITES = {
    "KXHIGHNY": Site(
        "NYC", "OKX", "Central Park-New York NY", 40.7789, -73.9692, "New_York"
    ),
    "KXHIGHCHI": Site(
        "MDW", "LOT", "Chicago Midway Airport-Cook IL", 41.7868, -87.7522, "Chicago"
    ),
    "KXHIGHMIA": Site(
        "MIA", "MFL", "Miami-Miami Dade FL", 25.7953, -80.2901, "New_York"
    ),
    "KXHIGHPHIL": Site(
        "PHL", "PHI", "Philadelphia-Philadelphia PA", 39.8721, -75.2411, "New_York"
    ),
    "KXHIGHAUS": Site(
        "AUS", "EWX", "Austin Bergstrom-Travis TX", 30.1945, -97.6699, "Chicago"
    ),
    "KXHIGHDEN": Site("DEN", "BOU", "Denver-Denver CO", 39.8561, -104.6737, "Denver"),
    "KXHIGHLAX": Site(
        "LAX", "LOX", "Los Angeles Airport CA", 33.9425, -118.4081, "Los_Angeles"
    ),
}
START = date(2026, 5, 1)
END = date(2026, 8, 1)
HOUR = 3600
GRID_URL = "https://single-runs-api.open-meteo.com/v1/forecast"
TEXT_URL = "https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py"


def utc(day):
    return calendar.timegm(day.timetuple())


def clock(day, site):
    # Daily climate highs use local standard time. In summer that window starts at
    # 01:00 civil time, while the trading decision stays at 09:00 on the local clock.
    zone = ZoneInfo("America/" + site.zone)
    standard = datetime(day.year, 1, 1, tzinfo=zone).utcoffset()
    start = utc(day) - int(standard.total_seconds())
    local = datetime(day.year, day.month, day.day, 9, tzinfo=zone)
    return start, int(local.timestamp())


def daily_grid(grid, model, day, site):
    field = "temperature_2m_" + model
    hours = grid["hourly"]["time"]
    if (
        grid["utc_offset_seconds"] != 0
        or hours[0] != utc(day)
        or grid["hourly_units"].get(field) != "°F"
    ):
        return None
    values = dict(zip(hours, grid["hourly"][field], strict=True))
    start, _ = clock(day, site)
    temps = [values.get(start + i * HOUR) for i in range(24)]
    # A missing afternoon hour can bias a maximum sharply downward.
    if all(v is not None and isfinite(v) for v in temps):
        return max(temps)
    return None


def point(text, issued, site):
    zone = ZoneInfo("America/" + site.zone)
    day = datetime.fromtimestamp(issued, zone).date()
    if issued + HOUR > clock(day, site)[1]:
        return None
    match = re.search(
        r"^" + re.escape(site.name) + r"[ \t]*\n([0-9.]+)N\s+([0-9.]+)W", text, re.M
    )
    if not match:
        return None
    distance = 111.2 * hypot(
        float(match[1]) - site.lat,
        (float(match[2]) + site.lon) * cos(radians(site.lat)),
    )
    if distance > 8:
        return None
    # Restrict parsing to one station block and the first labeled daytime high.
    block = text[match.end() :].split("$$")[0][:850]
    target = re.search(r"^Date\s+\w+\s+(\d\d/\d\d/\d\d)", block, re.M)
    value = re.search(r"^Max/Min[ \t]+(-?\d+)\b", block, re.M)
    if target and target[1] == day.strftime("%m/%d/%y") and value:
        return int(value[1])
    return None


def climate(text):
    # Do not confuse a preliminary afternoon report with the full prior climate day.
    label = re.search(r"CLIMATE SUMMARY FOR\s+([A-Z]+\s+\d{1,2}\s+\d{4})", text.upper())
    high = re.search(
        r"TEMPERATURE\s*\(F\)\s+YESTERDAY\s+MAXIMUM\s+(-?\d+)\b", text.upper()
    )
    if label and high:
        return datetime.strptime(label[1], "%B %d %Y").date(), int(high[1])
    return None


def fetch(path, url, **params):
    if path.exists():
        return
    for attempt in range(4):
        try:
            resp = requests.get(
                url,
                params=params,
                timeout=50,
                headers={
                    "User-Agent": "weather-research/1 (https://github.com/ayan-goel/prediction-market-bot)"
                },
            )
            if resp.status_code == 400 and "model run is not available" in resp.text:
                return
            resp.raise_for_status()
            if path.suffix == ".zip" and not resp.content.startswith(b"PK"):
                raise ValueError("bad bulletin archive")
            if path.suffix == ".json":
                resp.json()
            path.write_bytes(resp.content)
            return
        except (requests.RequestException, ValueError):
            if attempt == 3:
                print("missing", path.name, flush=True)
                return
            time.sleep(2 ** (attempt + 1))


def grid_rows(cache):
    day = START
    while day < END:
        path = cache / f"{day}.json"
        params = dict(
            latitude=",".join(str(s.lat) for s in SITES.values()),
            longitude=",".join(str(s.lon) for s in SITES.values()),
            run=f"{day}T00:00",
            timeformat="unixtime",
            hourly="temperature_2m",
            temperature_unit="fahrenheit",
            forecast_days=2,
            timezone="GMT",
        )
        models = ("gfs_global", "gfs_hrrr")
        fetch(path, GRID_URL, models=",".join(models), **params)
        # The archive rejects a combined request when either run is unavailable.
        # Keep the other source on exactly the original cycle and target day.
        for names in [models] if path.exists() else [(name,) for name in models]:
            source = path
            if len(names) == 1:
                source = cache / f"{day}-{names[0]}.json"
                fetch(source, GRID_URL, models=names[0], **params)
                if not source.exists():
                    continue
            data = json.loads(source.read_text())
            for (series, site), item in zip(SITES.items(), data, strict=True):
                if (
                    abs(item["latitude"] - site.lat) > 0.35
                    or abs(item["longitude"] - site.lon) > 0.35
                ):
                    raise ValueError("unexpected model grid coordinates")
                for model in names:
                    if len(names) == 1:
                        for block in ("hourly", "hourly_units"):
                            item[block]["temperature_2m_" + model] = item[block][
                                "temperature_2m"
                            ]
                    value = daily_grid(item, model, day, site)
                    if value is not None:
                        yield series, day, model, utc(day), utc(day) + 8 * HOUR, value
        day += timedelta(days=1)
        if not (cache / f"{day}.json").exists():
            time.sleep(0.6)


def texts(cache, pil):
    for month in (5, 6, 7):
        start = date(2026, month, 1)
        end = date(2026, month + 1, 1)
        if month == 7:
            end += timedelta(days=2)
        path = cache / f"{pil}-{month}.zip"
        if not path.exists():
            fetch(
                path,
                TEXT_URL,
                pil=pil,
                fmt="zip",
                limit=9999,
                sdate=start.isoformat() + "T00:00Z",
                edate=end.isoformat() + "T00:00Z",
            )
            time.sleep(0.45)
        if not path.exists():
            continue
        with ZipFile(path) as z:
            for member in z.infolist():
                label = re.match(pil + r"_(\d{12})", member.filename)
                if not label:
                    continue
                at = datetime.strptime(label[1], "%Y%m%d%H%M").replace(
                    tzinfo=timezone.utc
                )
                bulletin = z.read(member).decode("ascii", "replace").replace("\r", "")
                if not re.search(
                    r"^[A-Z0-9]{6} [A-Z0-9]{4} " + at.strftime("%d%H%M") + r"\b",
                    bulletin,
                    re.M,
                ):
                    continue
                yield int(at.timestamp()), bulletin


def nws_rows(cache):
    for series, site in SITES.items():
        candidates = {}
        if site.cli == "DEN":
            continue
        for issued, text in texts(cache, "PFM" + site.office):
            value = point(text, issued, site)
            day = datetime.fromtimestamp(
                issued, ZoneInfo("America/" + site.zone)
            ).date()
            if not START <= day < END or value is None:
                continue
            if day not in candidates or issued > candidates[day][0]:
                candidates[day] = (issued, value)
        for day, (issued, value) in sorted(candidates.items()):
            yield series, day, "nws_point", issued, issued + HOUR, value


def cli_rows(cache):
    for series, site in SITES.items():
        for issued, text in texts(cache, "CLI" + site.cli):
            row = climate(text)
            if row and START <= row[0] < END:
                yield series, row[0], issued, row[1]


def mav(row, station):
    if row["model"] != "GFS" or row["station"] != station or not row["n_x"]:
        return
    run = datetime.fromisoformat(row["runtime"])
    valid = datetime.fromisoformat(row["ftime"])
    # On a 00Z GFS MOS card the first next-day 00Z N/X is the daytime high.
    # The following 12Z N/X is the overnight low and must never be substituted.
    if run.time() != datetime.min.time() or valid != run + timedelta(days=1):
        return
    high = float(row["n_x"])
    if START <= run.date() < END and 0 <= high <= 150 and high.is_integer():
        return run.date(), int(high)


def mos_rows(cache):
    for series, site in SITES.items():
        station = "K" + site.cli
        path = cache / (station + ".csv")
        if not path.exists():
            fetch(
                path,
                "https://mesonet.agron.iastate.edu/cgi-bin/request/mos.py",
                station=station,
                model="GFS",
                sts=START.isoformat() + "T00:00Z",
                ets=END.isoformat() + "T00:00Z",
            )
            time.sleep(0.5)
        if not path.exists():
            continue
        received = {}
        with path.open() as f:
            for row in csv.DictReader(f):
                result = mav(row, station)
                if result:
                    day, high = result
                    if day in received and received[day] != high:
                        raise ValueError("conflicting MOS values")
                    received[day] = high
        for day, value in received.items():
            yield series, day, "gfs_mos", utc(day), utc(day) + 8 * HOUR, value


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("source", choices=["grid", "nws", "climate", "mos"])
    p.add_argument("cache", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    args.cache.mkdir(exist_ok=True, parents=True)
    rows = {"grid": grid_rows, "nws": nws_rows, "climate": cli_rows, "mos": mos_rows}[
        args.source
    ]
    with args.output.open("w") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(
            ("series", "day", "issued", "high")
            if args.source == "climate"
            else ("series", "day", "source", "issued", "available", "forecast")
        )
        writer.writerows(sorted(rows(args.cache)))
