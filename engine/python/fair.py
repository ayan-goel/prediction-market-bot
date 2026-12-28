"""Map paired sportsbook prices and named economic releases to binary contracts."""

from collections import defaultdict
from datetime import datetime
from math import isfinite
import re
from statistics import NormalDist, median
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")


def devig(a, b):
    def implied(american):
        if not isfinite(american) or abs(american) < 100:
            raise ValueError("invalid American odds")
        return 100 / (100 + american) if american > 0 else -american / (100 - american)

    x, y = implied(a), implied(b)
    return x / (x + y)


def pair(lines, kind):
    # Both outcomes must be from the same book and market. Never pair two best prices
    # from different books or interpolate a spread across a key number.
    if len(lines) != 2 or any(
        v.get("is_live")
        or v.get("is_alt_market")
        or v.get("line_status") != "normal"
        or v.get("book_parent_id") is None
        or not v.get("odds")
        for v in lines
    ):
        return None
    byside = {v["side"]: v for v in lines}
    sides = ("over", "under") if kind == "total" else ("home", "away")
    if set(byside) != set(sides):
        return None
    a, b = [byside[k] for k in sides]
    if a["market_id"] != b["market_id"] or a["book_parent_id"] != b["book_parent_id"]:
        return None
    x, y = a["value"], b["value"]
    if kind != "moneyline" and (
        x is None or abs(x) % 1 != 0.5 or y != (x if kind == "total" else -x)
    ):
        return None
    return a["book_parent_id"], x, devig(a["odds"], b["odds"])


def sports(league, games, labels, now):
    prices = defaultdict(dict)
    starts = {}
    ambiguous = set()
    for game in games:
        start = datetime.fromisoformat(game["start_time"])
        if game.get("status") != "scheduled" or start.timestamp() <= now:
            continue
        day = start.astimezone(NY)
        teams = {t["id"]: t for t in game["teams"]}
        home, away = [teams[game[side + "_team_id"]] for side in ("home", "away")]
        h, a = home["abbr"], away["abbr"]
        poly_league = {"ncaab": "cbb", "ncaaf": "cfb"}.get(league, league)
        name = (
            poly_league
            + "-"
            + a.lower()
            + "-"
            + h.lower()
            + "-"
            + day.date().isoformat()
        )
        prefix = "K:KX" + ("NCAAMB" if league == "ncaab" else league.upper())
        suffix = "-" + day.strftime("%y%b%d").upper() + a + h + "-"

        def add(key, prob, book):
            if not key:
                return
            if key in starts and starts[key] != int(start.timestamp()):
                ambiguous.add(key)
            starts[key] = int(start.timestamp())
            prices[key][book] = prob

        for market in game["markets"].values():
            for kind in ("moneyline", "spread", "total"):
                line = pair(market.get("event", {}).get(kind) or [], kind)
                if not line:
                    continue
                book, line_value, p = line
                if kind == "moneyline":
                    # NFL moneylines can push on a tie. Do not turn a two-way book into
                    # a win probability with different settlement terms.
                    if league == "nfl":
                        continue
                    for team, prob in ((home, p), (away, 1 - p)):
                        add(prefix + "GAME" + suffix + team["abbr"], prob, book)
                        if home["display_name"] != away["display_name"]:
                            for title in {
                                team["display_name"],
                                team.get("full_name", team["display_name"]),
                            }:
                                add(labels.get(name + " / " + title), prob, book)
                elif kind == "spread":
                    side, team, prob = (
                        ("home", home, p) if line_value < 0 else ("away", away, 1 - p)
                    )
                    # Kalshi encodes "wins by over 3.5" with the first winning integer, 4.
                    mark = abs(line_value)
                    add(
                        prefix
                        + "SPREAD"
                        + suffix
                        + team["abbr"]
                        + str(int(mark + 0.5)),
                        prob,
                        book,
                    )
                    for title in {
                        team["display_name"],
                        team.get("full_name", team["display_name"]),
                    }:
                        slug = f"{name}-spread-{side}-{int(mark)}pt5 / " + title
                        add(labels.get(slug), prob, book)
                else:
                    add(prefix + "TOTAL" + suffix + str(int(line_value + 0.5)), p, book)
                    add(
                        labels.get(f"{name}-total-{int(line_value)}pt5 / Over"), p, book
                    )
    # Require three independent parent books. The median limits the pull of a stale outlier.
    return {
        key: (median(group.values()), starts[key], len(group))
        for key, group in prices.items()
        if len(group) >= 3 and key not in ambiguous
    }


def threshold(center, sigma, strike):
    if not all(map(isfinite, (center, sigma, strike))) or sigma <= 0:
        raise ValueError("invalid distribution")
    return 1 - NormalDist(center, sigma).cdf(strike)


def barrier(ticker):
    return float(ticker.split("-T")[-1])


def fed(effr, price):
    # A no-meeting month after one decision isolates the expected effective-rate change.
    # A larger move is outside the binary hold/hike model, not a certain hike.
    probability = (100 - price - effr) / 0.25
    return probability if 0 <= probability <= 1 else None


def nyc(high, sigma=3.0):
    # The daily climate report publishes whole degrees. Half-degree boundaries partition
    # the less-than, inclusive two-degree ranges and greater-than markets without overlap.
    out = {"T40": 1 - threshold(high, sigma, 39.5), "T47": threshold(high, sigma, 47.5)}
    for floor in (40, 42, 44, 46):
        out[f"B{floor}.5"] = threshold(high, sigma, floor - 0.5) - threshold(
            high, sigma, floor + 1.5
        )
    return out


def cleveland(html, month):
    # The first table is month over month. Never substitute the annual rate below it.
    match = re.search(
        r"<tr><td>" + re.escape(month) + r"</td><td>(-?\d+\.\d+)</td>", html
    )
    if not match:
        raise ValueError("monthly CPI nowcast unavailable")
    return float(match[1])
