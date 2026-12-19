"""Reconstruct the fixed NWS daily-high sample from public Kalshi and IEM archives."""

import math
from datetime import date, datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo


# Bind the rule's place name to the event's CLI link. City-only descriptions
# (especially Denver) are insufficient to identify a station on their own.
SITES = {
    "KXHIGHNY": ("KNYC", "OKX", "New_York", "in Central Park, New York"),
    "KXHIGHCHI": ("KMDW", "LOT", "Chicago", "at Chicago Midway, IL"),
    "KXHIGHPHIL": ("KPHL", "PHI", "New_York", "at Philadelphia International Airport"),
    "KXHIGHMIA": ("KMIA", "MFL", "New_York", "at Miami International Airport"),
    "KXHIGHAUS": ("KAUS", "EWX", "Chicago", "in Austin Bergstrom"),
    "KXHIGHDEN": ("KDEN", "BOU", "Denver", "in Denver, CO"),
    "KXHIGHLAX": ("KLAX", "LOX", "Los_Angeles", "in Los Angeles Airport, CA"),
}
DAYS = [date(2026, 5, 1) + timedelta(days=i) for i in range(92)]


def decision(series, day):
    zone = ZoneInfo("America/" + SITES[series][2])
    return int(datetime.combine(day, datetime.min.time(), zone).replace(hour=9).timestamp())


def event_id(series, day):
    return f"{series}-{day.strftime('%y%b%d').upper()}"


def bounds(m):
    # Tails are strict while the two-degree interior ranges include both ends.
    a, b = m.get("floor_strike"), m.get("cap_strike")
    if m["strike_type"] == "less" and a is None and isinstance(b, int):
        return None, b - 1, f"T{b}", f"less than {b}"
    if m["strike_type"] == "greater" and b is None and isinstance(a, int):
        return a + 1, None, f"T{a}", f"greater than {a}"
    if m["strike_type"] == "between" and isinstance(a, int) and b == a + 1:
        return a, b, f"B{a}.5", f"between {a}-{b}"
    raise ValueError("unexpected strike")


def primary_rule(series, day, words):
    place = SITES[series][3]
    report = "the National Weather Service's Climatological Report (Daily)"
    if series == "KXHIGHCHI":
        terms = f", is {words}° according to {report}"
    else:
        terms = f" as reported by {report}, is {words}°"
    return (
        f"If the highest temperature recorded {place} for {day:%B %d, %Y}"
        f"{terms}, then the market resolves to Yes."
    )


def verify(series, day, event, markets, obs):
    """Reject an entire event if any contract, outcome or NWS source disagrees."""
    key = event_id(series, day)
    station, office, _, _ = SITES[series]
    sources = event["settlement_sources"]
    source_url = f"https://forecast.weather.gov/product.php?site={office}&product=CLI&issuedby={station[1:]}"
    if (
        event["series_ticker"] != series or event["event_ticker"] != key
        or not event["mutually_exclusive"] or len(markets) != 6
        or len(sources) != 1 or sources[0]["url"] != source_url
        or not sources[0]["name"].startswith("NWS Climatological Report")
        or event.get("fee_type_override") is not None
        or event.get("fee_multiplier_override") is not None
    ):
        raise ValueError("ineligible event, source or fee override")

    # KXHIGHNY-26JUN23-T78 has a blank value. The high is event-wide, so require
    # agreement of the other five, the independent CLI archive and all six payouts.
    highs = [Decimal(m["expiration_value"]) for m in markets if m["expiration_value"]]
    if (
        len(highs) < 5 or len(set(highs)) != 1 or not highs[0].is_finite()
        or highs[0] != int(highs[0]) or highs[0] != obs["high"]
        or obs["station"] != station or obs["valid"] != day.isoformat()
        or f"CLI{station[1:]}" not in obs["product"].split("-")
    ):
        raise ValueError("missing, fractional or inconsistent daily high")
    actual = int(highs[0])
    when = decision(series, day)
    rows = []
    for m in markets:
        low, high, suffix, words = bounds(m)
        yes = int((low is None or actual >= low) and (high is None or actual <= high))
        opened, closed, settled = (datetime.fromisoformat(m[k]) for k in ("open_time", "close_time", "settlement_ts"))
        if (
            m["event_ticker"] != key or m["ticker"] != f"{key}-{suffix}"
            or m["rules_primary"] != primary_rule(series, day, words)
            or "NWS Climatological Report (Daily)" not in m["rules_secondary"]
            or m["market_type"] != "binary" or m["status"] != "finalized"
            or m["result"] != ("yes" if yes else "no")
            or Decimal(m["settlement_value_dollars"]) != yes
            or any(t.tzinfo is None for t in (opened, closed, settled))
            or not opened.timestamp() < when < when + 60 <= closed.timestamp() <= settled.timestamp()
        ):
            raise ValueError(f"unverified rules, timing or payout for {m['ticker']}")
        # Round upward so a training cutoff cannot expose a label prematurely.
        rows.append(dict(
            series=series, day=day.isoformat(), ticker=m["ticker"], decision=when,
            settlement=math.ceil(settled.timestamp()), low=low, high=high, actual=actual, yes=yes,
        ))

    rows.sort(key=lambda r: r["low"] if r["low"] is not None else -math.inf)
    if (
        rows[0]["low"] is not None or rows[-1]["high"] is not None
        or any(a["high"] is None or a["high"] + 1 != b["low"] for a, b in zip(rows, rows[1:]))
        or sum(r["yes"] for r in rows) != 1
        or len({r["settlement"] for r in rows}) != 1
    ):
        raise ValueError("incomplete partition or conflicting settlements")
    return rows
