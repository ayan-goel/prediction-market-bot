"""Map frozen instruments to adjacent implications and complete partitions.

Compare public contract terms, never prices or results. Payoff floors assume
ordinary settlement of every leg under the common rule (see docs/logic.md).
"""

import argparse
from collections import Counter, defaultdict
from decimal import Decimal
import gzip
from itertools import pairwise
import json
from pathlib import Path
import re
import time

import requests


K = re.compile(
    r"KX(?:(NBA|NFL|NHL|NCAAF|NCAAMB|NCAAWB|EPL|LALIGA|SERIEA|BUNDESLIGA)"
    r"(GAME|(?:[1-4][HQ])?(?:TEAMTOTAL|TOTAL|SPREAD)|TOTALPRECISE|"
    r"PTS|AST|REB|PRA|3PT|STL|BLK|PASSYDS|RSHYDS|RECYDS|REC)-"
    r"(\d{2}[A-Z]{3}\d{2})([A-Z0-9]+)|"
    r"((?:HIGH|LOW)[A-Z]{2,6})-(\d{2}[A-Z]{3}\d{2})|"
    r"(BTCD|ETHD|INXU|NASDAQ100U|CPI)-([A-Z0-9]+))-(.+)"
)
P_GAME = re.compile(
    r"(([a-z0-9]+)-([a-z0-9]+)-([a-z0-9]+)-\d{4}-\d\d-\d\d)-"
    r"(?:(total|spread-home|spread-away)-(\d+)pt5|([a-z0-9]+))"
)
P_WEATHER = re.compile(r"(highest|lowest)-temperature-in-([a-z-]+-on-[a-z]+-\d+-\d{4})-.+")
P_PRICE = re.compile(r"(bitcoin|ethereum|solana)-above-(\d+)(k?)-on-([a-z]+-\d+-\d{4})")
SOCCER = {"epl", "lal", "sea", "bun"}
K_URL = "https://external-api.kalshi.com/trade-api/v2/markets"
P_URL = "https://gamma-api.polymarket.com/markets"
K_FIELDS = ("ticker event_ticker strike_type floor_strike cap_strike yes_sub_title "
            "rules_primary rules_secondary market_type notional_value_dollars")
P_FIELDS = ("slug question outcomes line clobTokenIds sportsMarketType description "
            "groupItemTitle negRisk gameStartTime")


def candidates(rows):
    # Keep original tape offsets even when a later addition sits between two legs.
    ids = Counter(r["id"] for r in rows if r.get("main") is True)
    for i, r in enumerate(rows):
        if (r.get("main") is not True or ids[r["id"]] != 1
                or not r.get("expiry") or r["expiry"] <= 0 or r.get("taker") is None):
            continue
        label = r["label"].split(" / ")[0]
        if r["id"] == "K:" + label and K.fullmatch(label):
            yield i, "K", label
        elif r["id"].startswith("P:") and re.fullmatch("[a-z0-9-]+", label):
            game = P_GAME.fullmatch(label)
            if (P_WEATHER.fullmatch(label) or P_PRICE.fullmatch(label)
                    or (game and (game[5] or game[2] in SOCCER and game[7] in {game[3], game[4], "draw"}))):
                yield i, "P", label


def fetch(rows):
    """Request both open and closed listings to avoid conditioning on survival."""
    def get(url, **params):
        for attempt in range(6):
            response = session.get(url, params=params, timeout=30, allow_redirects=False)
            if response.status_code != 429 and response.status_code < 500:
                break
            time.sleep(2**attempt)
        response.raise_for_status()
        return response.json()

    def save(m, venue, key):
        # Only public predicate fields may enter the cache or the matcher.
        fields = K_FIELDS if venue == "K" else P_FIELDS
        data[key] = {field: m.get(field) for field in fields.split()}
        if venue == "P":
            data[key]["events"] = [event["id"] for event in m.get("events", [])]

    data = {}
    wanted = defaultdict(set)
    for _, venue, key in candidates(rows):
        wanted[venue].add(key)
    with requests.Session() as session:
        for venue, keys in wanted.items():
            names = sorted(keys)
            for offset in range(0, len(names), 75):
                batch = names[offset:offset + 75]
                if venue == "K":
                    for m in get(K_URL, tickers=",".join(batch), limit=1000)["markets"]:
                        if m["ticker"] in batch:
                            save(m, venue, m["ticker"])
                    time.sleep(0.5)
                else:
                    for params in ({}, {"closed": "true"}):
                        missing = sorted(set(batch) - data.keys())
                        if missing:
                            for m in get(P_URL, slug=missing, limit=100, **params):
                                if m["slug"] in missing:
                                    save(m, venue, m["slug"])
                    for slug in sorted(set(batch) - data.keys()):
                        m = get(P_URL + "/slug/" + slug)
                        if m["slug"] == slug:
                            save(m, venue, slug)
            missing = keys - data.keys()
            if missing:
                raise ValueError(f"Missing public rule for {min(missing)}")
    return data


def kalshi(key, m):
    league, kind, day, teams, station, date, asset, period, suffix = K.fullmatch(key).groups()
    event = key.removesuffix("-" + suffix)
    primary, secondary = m["rules_primary"], m["rules_secondary"]
    if (m["ticker"] != key or event != m["event_ticker"] or not primary
            or m["market_type"] != "binary" or m["notional_value_dollars"] != "1.0000"):
        return
    strike, low, high = m["strike_type"], m["floor_strike"], m["cap_strike"]
    scope = (event, secondary)
    if station:
        # Exclusive tails and inclusive interiors must meet on the published grid.
        site, _, rule = primary.partition(" is ")
        if "temperature recorded at " not in site or " according to The Weather Company" not in rule:
            return
        if "° fahrenheit" in rule:
            step = Decimal(1)
        elif "°C" in rule:
            step = Decimal("0.1")
        else:
            return
        lo = Decimal(str(low)) if low is not None else None
        hi = Decimal(str(high)) if high is not None else None
        if any(v % step for v in (lo, hi) if v is not None):
            return
        if strike == "less" and hi is not None and lo is None:
            predicate = f"less than {hi}"
            hi -= step
        elif strike == "greater" and lo is not None and hi is None:
            predicate = f"greater than {lo}"
            lo += step
        elif strike == "between" and None not in (lo, hi):
            predicate = f"between {lo}-{hi}" if step == 1 else f"between {lo} and {hi}"
        else:
            return
        unit = "° fahrenheit" if step == 1 else "°C"
        if rule != f"{predicate}{unit} according to The Weather Company, then the market resolves to Yes.":
            return
        return "weather", "k_temp_" + date, (scope, site, step), (lo, hi, step)

    if asset:
        match = re.search(r"(?:is above|by more than) (-?[0-9]+(?:\.[0-9]+)?)", primary)
        if not match or strike not in {"greater", "greater_or_equal"} or low is None:
            return
        # Index tickers can encode one increment below the inclusive public floor.
        level = Decimal(match[1])
        expected = level + (Decimal(1).scaleb(level.as_tuple().exponent)
                            if strike == "greater_or_equal" else 0)
        if Decimal(str(low)) != expected:
            return
        template = primary[:match.start(1)] + "#" + primary[match.end(1):]
        return "price", f"k_{asset}_{period}", (scope, template, strike), level

    cluster = f"k_{league}_{day}{teams}"
    if kind == "GAME":
        soccer = league in {"EPL", "LALIGA", "SERIEA", "BUNDESLIGA"}
        name = m["yes_sub_title"]
        prefix = f"If {name} wins the "
        if soccer and suffix == "TIE" and name == "Tie":
            prefix = "If Tie is the result of the "
        if (strike != "structured" or not primary.startswith(prefix)
                or (soccer and "90 minutes plus stoppage time" not in primary[len(prefix):])
                or (league == "NFL" and "$0.50 for each team" not in secondary)):
            return
        family = "soccer" if soccer else "sides"
        return family, cluster, (scope, primary[len(prefix):], teams), (suffix, name)

    if strike != "greater" or low is None or low % 1 != 0.5 or high is not None:
        return
    cut = int(low + 0.5)
    if "TOTAL" in kind or "SPREAD" in kind:
        family = "spread" if "SPREAD" in kind else "total"
        match = re.search(r"(?:over|more than|above) (\d+\.5) ", primary)
        if not match or float(match[1]) != low:
            return
        subject = suffix.removesuffix(str(cut))
        if subject == suffix or not re.fullmatch("[A-Z0-9]*", subject):
            return
        rule = primary[:match.start(1)] + "#" + primary[match.end(1):]
    else:
        family = "player"
        subject, _, value = suffix.rpartition("-")
        if not subject or value != str(cut) or f" records {cut}+ " not in primary:
            return
        rule = primary.replace(f" records {cut}+ ", " records #+ ")
    return family, cluster, (scope, subject, rule), cut


def polymarket(row, key, m):
    outcomes, ids = json.loads(m["outcomes"]), json.loads(m["clobTokenIds"])
    if (len(ids) != 2 or len(set(ids)) != 2 or len(outcomes) != 2 or len(set(outcomes)) != 2
            or row["id"] != "P:" + ids[0] or m["slug"] != key
            or row["label"] != key + " / " + outcomes[0] or len(m["events"]) != 1):
        return
    event, text = m["events"][0], m["description"]
    if weather := P_WEATHER.fullmatch(key):
        raw = re.sub(r"^(-?\d+)-(-?\d+)°F$", r"\1°F to \2°F", m["groupItemTitle"])
        title = re.fullmatch(r"(-?\d+)°([CF])(?: to (-?\d+)°\2| or (below|higher))?", raw)
        if (not title or outcomes != ["Yes", "No"] or not m["negRisk"]
                or "rounded to the nearest whole degree" not in text
                or f"whole degrees {'Celsius' if title[2] == 'C' else 'Fahrenheit'}" not in text):
            return
        lo = None if title[4] == "below" else int(title[1])
        hi = None if title[4] == "higher" else int(title[3] or title[1])
        return "weather", "p_temp_" + weather[2], (event, weather[1], text, title[2]), (lo, hi, 1)

    if price := P_PRICE.fullmatch(key):
        line = int(price[2]) * (1000 if price[3] else 1)
        if (outcomes == ["Yes", "No"] and f"above ${line:,} on " in m["question"]
                and "Binance 1 minute candle" in text and "higher than the price specified" in text):
            return "price", f"p_{price[1]}_{price[4]}", (event, text), line
        return

    game, _, first, second, kind, number, side = P_GAME.fullmatch(key).groups()
    cluster = "p_" + game
    market = m["sportsMarketType"]
    scope = (event, m["gameStartTime"])
    if not kind:
        # The draw contract takes the fallback payout when no official result exists.
        title = m["groupItemTitle"]
        predicate = "the game ends in a draw" if side == "draw" else f"{title} wins"
        condition = f'If {predicate}, this market will resolve to "Yes".'
        if (market != "moneyline" or outcomes != ["Yes", "No"] or not m["negRisk"]
                or condition not in text or "90 minutes of regular play plus stoppage time" not in text):
            return
        header, fallback = text.split(condition, 1)
        answer = "Yes" if side == "draw" else "No"
        if f'that time, this market will resolve to "{answer}"' not in fallback:
            return
        otherwise, _, fallback = fallback.partition("no-result provisions apply.")
        opposite = "No" if side == "draw" else "Yes"
        if ('Otherwise, this market will resolve to "No".' not in otherwise
                or not fallback or f'"{opposite}"' in fallback):
            return
        scope = (scope, header, otherwise, fallback.replace(f'"{answer}"', "#"), (first, second))
        return "soccer", cluster, scope, (side, title)

    line, cut = int(number) + 0.5, int(number) + 1
    if kind == "total":
        if (market != "totals" or outcomes != ["Over", "Under"] or m["line"] != line
                or not m["question"].endswith(f"O/U {line}")
                or 'will resolve to "Over" if ' not in text or 'will resolve to "Under"' not in text
                or f"combine to score {cut} or more " not in text
                or not re.search(rf"combined total is (?:less|fewer) than {cut}(?: points| goals)?,", text)):
            return
        rule = text.replace(f"score {cut} or more", "score # or more").replace(
            f"than {cut},", "than #,"
        )
        rule = re.sub(rf"(?<=fewer than ){cut} ", "# ", rule)
        return "total", cluster, (scope, rule), cut

    team = outcomes[0]
    if (market != "spreads" or m["line"] != -line or m["question"] != f"Spread: {team} (-{line})"
            or f'will resolve to "{team}" if ' not in text or not re.search(rf"wins? the (?:game|match) by {cut} or more ", text)):
        return
    rule = text.replace(f"by {cut} or more", "by # or more")
    return "spread", cluster, (scope, kind, tuple(outcomes), rule), cut


LADDERS = {
    "total": "Score totals for one game, period and scoring unit",
    "spread": "Winning margins for one team and period",
    "player": "One player's thresholds for the same statistic and game",
    "price": "Thresholds on one dated index, price or CPI observation",
}
PARTITIONS = {
    "weather": "Temperature ranges covering every reported value for one station and day",
    "sides": "Both sides of a two-team game with a common winner rule",
    "soccer": "Two wins and a draw for the same regulation result",
}


def catalog():
    out = {}
    caution = "The floor assumes normal settlement. Fair price rulings and partial fills can lose money."
    for family, subject in LADDERS.items():
        out["logic_" + family] = [
            subject + " may violate price ordering.",
            "Buy YES at the lower strike and NO at the next higher strike for less than $1.",
            caution,
            "Require repeated net gaps across independent events after fees and delayed fills.",
        ]
    for family, subject in PARTITIONS.items():
        for side, direction, cost in [("YES", "below", "$1"), ("NO", "above", "$1 per leg less $1 overall")]:
            out[f"logic_{family}_{direction}"] = [
                subject + f" may trade {direction} par.",
                f"Buy every {side} for a combined cost below {cost}.",
                caution,
                "Require complete synchronized fills across multiple independent events after costs.",
            ]
    return out


def complete(family, venue, scope, values):
    if family == "weather":
        # A gap breaks the YES floor. An overlap breaks the NO floor.
        if len(values) < 3 or values[0][0] is not None or values[-1][1] is not None:
            return False
        if any(lo is None or hi is None or lo > hi for lo, hi, _ in values[1:-1]):
            return False
        return all(left[1] is not None and right[0] is not None
                   and left[1] + left[2] == right[0] for left, right in pairwise(values))
    codes = {code for code, name in values}
    names = {name for code, name in values}
    expected = 3 if family == "soccer" else 2
    if len(codes) != expected or len(values) != expected or len(names) != expected:
        return False
    if venue == "P":
        return codes == {*scope[-1], "draw"}
    if family == "soccer":
        if "TIE" not in codes:
            return False
        codes.remove("TIE")
    a, b = codes
    return scope[-1] in (a + b, b + a)


def baskets(rows, data):
    groups = defaultdict(list)
    for index, venue, key in candidates(rows):
        if key not in data:
            raise ValueError(f"Missing public rule for {key}")
        m = data[key]
        result = kalshi(key, m) if venue == "K" else polymarket(rows[index], key, m)
        if result:
            family, cluster, scope, value = result
            groups[family, cluster, venue, scope].append((value, index))

    def emit(slug, cluster, payoff, legs):
        expiry = min(rows[i]["expiry"] for sign, i in legs)
        codes = ",".join(f"{sign}{i}" for sign, i in legs)
        uid = slug + "_" + "_".join(str(i) for sign, i in legs)
        return slug, uid, cluster, payoff, int(expiry * 1_000_000), codes

    for (family, cluster, venue, scope), group in groups.items():
        if len(group) < 2:
            continue
        if family in LADDERS:
            # Adjacent observed strikes give a linear scan and one implication per edge.
            if len({v for v, _ in group}) != len(group):
                continue
            for (_, low), (_, high) in pairwise(sorted(group)):
                yield emit("logic_" + family, cluster, 1, [("+", low), ("-", high)])
        else:
            if family == "weather":
                group.sort(key=lambda pair: (pair[0][0] is not None, pair[0][0]))
            if not complete(family, venue, scope, [v for v, _ in group]):
                continue
            for direction, sign, payoff in [("below", "+", 1), ("above", "-", len(group) - 1)]:
                yield emit(f"logic_{family}_{direction}", cluster, payoff, [(sign, i) for _, i in group])


def write(path, results):
    # Finish validation before replacing definitions used by the separate scanner.
    results = list(results)
    counts = Counter()
    with path.open("w", encoding="utf-8") as out:
        for row in results:
            counts[row[0]] += 1
            print(*row, sep="\t", file=out)
    Path(str(path) + ".json").write_text(json.dumps(catalog(), indent=2) + "\n")
    print(dict(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cache", type=Path, help="Read or create a gzip JSON snapshot of public rules")
    args = parser.parse_args()
    with args.manifest.open() as source:
        rows = [json.loads(line) for line in source]
    if args.cache and args.cache.exists():
        with gzip.open(args.cache) as cache:
            rules = json.load(cache)
    else:
        rules = fetch(rows)
        if args.cache:
            with gzip.open(args.cache, "wt") as cache:
                json.dump(rules, cache)
    write(args.output, baskets(rows, rules))
