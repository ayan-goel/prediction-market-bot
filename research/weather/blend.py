"""Extract native NBM daytime highs from archived 06Z NBE station cards."""

from datetime import UTC, date, datetime, time, timedelta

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
