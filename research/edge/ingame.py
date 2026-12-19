"""Exploratory Dec 18 score model. Receipt times are simulated, never live quotes."""

import argparse
import json
import math
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from statistics import NormalDist, stdev
from zoneinfo import ZoneInfo

import requests

DAY = date(2026, 12, 18)
NY = ZoneInfo("America/New_York")
SPORTS = {
    "nba": ("basketball/nba", 4, 720),
    "nhl": ("hockey/nhl", 3, 1200),
    "ncaab": ("basketball/mens-college-basketball", 2, 1200),
}
# First tape event through the last full second of each nominal recording.
WINDOWS = {
    "train": (1797622250118397, 1797643850000000),
    "holdout": (1797645119781028, 1797653219000000),
}

# Only reviewed college pairs. Each value gives Kalshi away, home and the
# Polymarket slug fragment, whose order can differ at neutral sites.
COLLEGE = {
    "GAST PITT": "GAST PITT gast-pitt",
    "MOST ISU": "MOSU ISU iowast-msrst",
    "LR KSU": "UALR KSU arlr-kanst",
    "FAU LUC": "FAU LCHI flatl-loych",
    "W&M RICH": "WM RICH wm-rich",
    "BING NIA": "BING NIAG bing-niagra",
    "ALST AF": "ALST AFA alast-airf",
    "GCU FLA": "GC FLA fl-gcan",
    "PDMT CHSO": "PIE CHSO piedmo-chsou",
    "TOCC GWEB": "TFC WEBB toccoa-gardwb",
    "CSU NEV": "CSU NEV colst-nevada",
    "SJSU STAN": "SJSU STAN sjst-stan",
    "MIZ IU": "MIZZ IND missr-ind",
    "IONA SMC": "IONA SMC iona-stmry",
    "SOU PAC": "SOU PAC south-pacfc",
    "CAM ECU": "CAMP ECU camp-ecar",
    "MVSU TULN": "MVSU TULN msvlst-tulane",
    "SCST WICH": "SCST WICH scarst-wichst",
    "FDU L-MD": "FDU LMD fairdk-loymd",
    "LEM SPU": "LMC SPC lemyn-stpete",
    "HPU LSU": "HP LSU hpnt-lsu",
    "UNCO COFC": "UNCO COFC ncol-char",
    "USI VAN": "USI VAN usi-vand",
    "PEPP MONT": "PEPP MONT pepp-mont",
    "BEL BRAD": "BEL BRAD belm-bradly",
    "UNI SIU": "UNI SIU niowa-sill",
    "DRKE DAV": "DRKE DAV drake-david",
    "UTU UCR": "UTU UCRV dxst-ucrvs",
    "WEB UCSB": "WEB UCSB webst-uscb",
    "SIUE VAL": "SIUE VALP siue-valp",
    "NHVN STBK": "NHC STON nhvn-stbr",
    "SDST EKU": "SDST EKY sdkst-ekent",
    "UNM UCI": "UNM UCI nmx-ucirv",
}
NBA = {"NY": "NYK", "WSH": "WAS", "GS": "GSW", "UTAH": "UTA", "NO": "NOP", "SA": "SAS"}
POLY_NHL = {"MTL": "mon", "VGK": "las"}
POLY_NAMES = {
    "San José State Spartans": "San Jose State Spartans",
    "SIU Edwardsville Cougars": "SIUE Cougars",
}


def unix_us(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError("missing UTC offset")
    return round(dt.timestamp() * 1_000_000)


def games(board, day=DAY):
    for event in board["events"]:
        if len(event["competitions"]) != 1:
            continue
        game = event["competitions"][0]
        start = datetime.fromisoformat(game["date"])
        if game["id"] != event["id"] or not game["id"].isdecimal():
            continue
        if start.tzinfo and start.astimezone(NY).date() == day:
            yield game


def teams(game):
    sides = {c["homeAway"]: c["team"] for c in game["competitors"]}
    return sides["away"], sides["home"]


def read_manifest(path):
    labels = {}
    with path.open() as stream:
        for row in map(json.loads, stream):
            label = row["label"]
            if row["main"] and ("26DEC18" in label or "-2026-12-18 / " in label):
                labels[label] = row["id"] if label not in labels else None
    return labels


def contracts(league, game, labels):
    away, home = teams(game)
    a, h = away["abbreviation"], home["abbreviation"]
    if league == "ncaab":
        pair = COLLEGE.get(f"{a} {h}")
        if not pair:
            return {}
        a, h, slug = pair.split()
        event = h + a if (a, h) in {("FAU", "LCHI"), ("DRKE", "DAV")} else a + h
        series, sport, field = "NCAAMB", "cbb", "displayName"
    else:
        if league == "nba":
            a, h = NBA.get(a, a), NBA.get(h, h)
            slug = f"{a}-{h}".lower()
        else:
            slug = POLY_NHL.get(a, a.lower()) + "-" + POLY_NHL.get(h, h.lower())
        event = a + h
        series, sport, field = league.upper(), league, "name"

    result = {}
    for is_home, code, team in ((False, a, away), (True, h, home)):
        ticker = f"KX{series}GAME-26DEC18{event}-{code}"
        if labels.get(ticker) == "K:" + ticker:
            result["K:" + ticker] = is_home
        # The manifest stores only token zero. The named outcome sets its side.
        name = POLY_NAMES.get(team[field], team[field])
        token = labels.get(f"{sport}-{slug}-{DAY} / {name}")
        if token and token.startswith("P:") and away[field] != home[field]:
            result[token] = is_home
    return result


def remaining(league, period, display):
    _, periods, length = SPORTS[league]
    minutes, _, seconds = display.rpartition(":")
    clock = int(minutes or 0) * 60 + float(seconds)
    if not (1 <= period <= periods and 0 <= clock <= length):
        return 0
    # Hockey displays elapsed time. Basketball displays time left in the period.
    left = length - clock if league == "nhl" else clock
    return (periods - period) * length + left


def estimates(league, game, plays, sigma):
    _, periods, length = SPORTS[league]
    away, home = (t["id"] for t in teams(game))
    start = unix_us(game["date"])
    latest = start
    scores = Counter()
    values = {}
    for play in plays:
        # A score without a real timestamp cannot be placed on the replay clock.
        if not play.get("wallclock"):
            if play.get("scoringPlay"):
                break
            continue
        at = unix_us(play["wallclock"])
        left = remaining(league, play["period"]["number"], play["clock"]["displayValue"])
        # An impossible clock or unidentified scorer breaks the causal score chain.
        if (periods * length - left) * 1_000_000 > at - start:
            break
        if play["scoringPlay"]:
            scorer = play["team"]["id"]
            if scorer not in (home, away) or play["scoreValue"] not in (1, 2, 3):
                break
            scores[scorer] += play["scoreValue"]
        if at < latest:
            continue
        latest = at
        # Avoid carrying a delayed forecast into the buzzer or overtime. Also
        # reject published score jumps unsupported by the scoring plays so far.
        if left <= 180:
            break
        if (scores[home], scores[away]) != (play["homeScore"], play["awayScore"]):
            continue
        sd = sigma * math.sqrt(left / (periods * length))
        prob = NormalDist().cdf((scores[home] - scores[away]) / sd)
        # Coalesce same-second plays in feed order before adding the assumed lag.
        values[at + 60_000_000] = prob
    return values


def rows(league, game, summary, markets, sigma):
    header = summary["header"]
    (match,) = header["competitions"]
    if (
        header["id"] != game["id"]
        or match["id"] != game["id"]
        or unix_us(match["date"]) != unix_us(game["date"])
        or [t["id"] for t in teams(match)] != [t["id"] for t in teams(game)]
    ):
        raise ValueError("summary mismatch")
    for received, p in estimates(league, game, summary["plays"], sigma).items():
        for key, home in markets.items():
            probability = p if home else 1 - p
            yield received, received + 120_000_000, key, probability, "ingame_" + league, 1


def load(cache, league, key):
    file = cache / f"{league}-{key}.json"
    if not file.exists():
        if isinstance(key, date):
            query = f"scoreboard?dates={key:%Y%m%d}&limit=500"
            if league == "ncaab":
                query += "&groups=50"
        else:
            query = "summary?event=" + key
        url = f"https://site.api.espn.com/apis/site/v2/sports/{SPORTS[league][0]}/{query}"
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        response.json()
        file.write_bytes(response.content)
    return json.loads(file.read_bytes())


def prior_scale(cache, league):
    # Freeze dispersion before either tape. Overtime would distort regulation margins.
    n = SPORTS[league][1]
    margins = {}
    for d in range(10, 17):
        day = date(2026, 12, d)
        for game in games(load(cache, league, day), day):
            if not game["status"]["type"]["completed"]:
                continue
            lines = {c["homeAway"]: c.get("linescores", [])[:n] for c in game["competitors"]}
            if all(len(side) == n for side in lines.values()):
                totals = {k: sum(x["value"] for x in side) for k, side in lines.items()}
                margins[game["id"]] = totals["home"] - totals["away"]
    return len(margins), stdev(margins.values())


def build(manifest, output, window, cache):
    cache.mkdir(parents=True, exist_ok=True)
    labels = read_manifest(manifest)
    first, end = WINDOWS[window]
    observations = []
    seen = set()
    for league in SPORTS:
        count, sigma = prior_scale(cache, league)
        print(league, count, sigma)
        for game in games(load(cache, league, DAY)):
            markets = contracts(league, game, labels)
            if not markets:
                continue
            if seen.intersection(markets):
                raise ValueError("ambiguous event mapping")
            seen.update(markets)
            summary = load(cache, league, game["id"])
            observations.extend(
                row for row in rows(league, game, summary, markets, sigma)
                if first <= row[0] < end
            )
    print(window, Counter(r[4] for r in observations))
    with output.open("x") as stream:
        for row in sorted(observations):
            print(*row, sep="\t", file=stream)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--window", required=True, choices=WINDOWS)
    parser.add_argument("--cache", required=True, type=Path)
    build(**vars(parser.parse_args()))
