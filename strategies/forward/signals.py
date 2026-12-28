"""Small, fixed forward baselines. No training, exchange I/O or model calls."""

from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import math
import re
from statistics import NormalDist, mean, stdev
import xml.etree.ElementTree as ET

BLS = {"KXCPI": "CUSR0000SA0", "KXPAYROLLS": "CES0000000001"}
HISTORY = datetime(2017, 1, 1, tzinfo=timezone.utc).timestamp()


def bls(doc, series):
    row, = doc["Results"]["series"]
    if doc["status"] != "REQUEST_SUCCEEDED" or row["seriesID"] != BLS[series]:
        raise ValueError("wrong BLS series")
    months = [x for x in row["data"] if x["period"] != "M13"][:13]
    points = [(date(int(x["year"]), int(x["period"][1:]), 1), float(x["value"]))
              for x in months]
    if len(points) < 10:
        raise ValueError("short BLS history")
    changes = []
    for (day, value), (prior, old) in zip(points, points[1:]):
        if (day - timedelta(days=1)).replace(day=1) != prior or not value > 0 or not old > 0:
            raise ValueError("missing BLS release")
        changes.append(100*(value/old-1) if series == "KXCPI" else 1000*(value-old))
    target = (points[0][0] + timedelta(days=32)).replace(day=1)
    # Blend recent and trailing changes. Floors guard against a run of nearly
    # identical releases creating an implausibly certain forecast.
    return dict(series=series, month=str(target), changes=changes,
                mean=(mean(changes[:3])+mean(changes))/2,
                sigma=max(stdev(changes), .12 if series == "KXCPI" else 75000))


def economic(model, event, cut):
    day = date.fromisoformat(model["month"])
    if event == f"{model['series']}-{day:%y%b}".upper():
        # Strict "above" rules on tenths of a percent or thousands of jobs.
        boundary = cut + (.05 if model["series"] == "KXCPI" else 500)
        return 1 - NormalDist(model["mean"], model["sigma"]).cdf(boundary)


def volatility(rows, now):
    end = int(now // 3600) * 3600
    prices = {r[0]: r[4] for r in rows if r[0] < end}
    # Exchange downtime can leave holes. Never treat the whole gap as an
    # hourly return. Use the latest 167 adjacent pairs within two weeks.
    hours = [t for t in sorted(prices, reverse=True) if t-3600 in prices
             and t >= end-335*3600][:167]
    if len(hours) < 167 or hours[0] != end-3600:
        raise ValueError("insufficient recent hourly returns")
    return stdev(math.log(prices[t]/prices[t-3600]) for t in hours)


def crypto(spot, sigma, hours, target):
    # A driftless price diffusion, with Coinbase as a proxy for CF Benchmarks.
    deviation = sigma * math.sqrt(hours)
    return 1 - NormalDist(math.log(spot)-deviation**2/2, deviation).cdf(math.log(target))


def quake(features, start, end, threshold, now):
    # Estimate intensity from full months preceding this contract. A threshold
    # already crossed in the live catalog is no longer a forward prediction.
    times = [f["properties"]["time"]/1000 for f in features if f["properties"]["mag"] >= threshold]
    if any(start <= t <= now for t in times):
        return None
    cutoff = min(start, now)
    count = sum(HISTORY <= t < cutoff for t in times)
    return -math.expm1(-count * (end - max(start, now)) / (cutoff - HISTORY))


def news(xml, now):
    items = []
    for item in ET.fromstring(xml).findall("./channel/item"):
        at = parsedate_to_datetime(item.findtext("pubDate")).timestamp()
        if 0 <= now - at <= 7*86400:
            text = " ".join(item.findtext(k, "") for k in ("title", "description"))
            items.append((at, text.casefold()))
    if not items:
        raise ValueError("no recent reporting")
    return items


def pressure(items, name):
    # A literal name and departure terms in the same item are a weak signal,
    # never treated as evidence that the contract has resolved.
    matches = [text for _, text in items if name.casefold() in text]
    departures = sum(bool(re.search(r"\b(resign\w*|fired|oust\w*|steps? down|quit\w*)\b", text))
                     for text in matches)
    return min(1.5, .12*len(matches) + .6*departures)


def lineup(depth, injuries, now):
    positions = depth["depthchart"][0]["positions"]
    players = [positions[k]["athletes"][0] for k in ("pg", "sg", "sf", "pf", "c")]
    starters = {p["id"]: p["displayName"] for p in players}
    if len(starters) != 5:
        raise ValueError("ambiguous first unit")
    statuses = {}
    for r in injuries:
        at = datetime.fromisoformat(r["date"]).timestamp()
        if at <= now:
            statuses[r["athlete"]["id"]] = r["status"]
    # A first-unit absence gets greater weight than an injured reserve.
    weights = {"Out": 1, "Day-To-Day": .35, "Questionable": .5, "Doubtful": .8}
    burden = sum(weights.get(status, 0) * (1 if player in starters else .15)
                 for player, status in statuses.items())
    return dict(first_unit=starters, injuries=statuses, burden=burden)


def title(text):
    text = re.sub(r"\s*\((?:single|single version)\)$", "", text.casefold())
    return re.sub("[^a-z0-9]", "", text)
