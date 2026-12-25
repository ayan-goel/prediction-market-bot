"""Join by the scheduled Eastern minute and both MLB clubs, never by winner."""

import argparse
import csv
import math
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from baseball.archive import EASTERN, SERIES, download, event_key
from weather.markets import quotes


@dataclass(frozen=True)
class Game:
    game_id: int
    ticker: str
    day: str
    decision: int
    first_pitch: int
    settlement: int
    home: str
    away: str
    home_runs: int
    away_runs: int
    rate: float
    bid: float | None
    ask: float | None
    next_bid: float | None
    next_ask: float | None

    @property
    def outcome(self):
        return int(self.home_runs > self.away_runs)


def timestamp(value):
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        raise ValueError("ambiguous timestamp")
    return dt.timestamp()


def rate_at(event, changes, when):
    # Event overrides supersede the series schedule. The current series multiplier
    # alone cannot reconstruct either side of the August fee change.
    base = max((c for c in changes if c["series_ticker"] == SERIES
                and timestamp(c["scheduled_ts"]) <= when),
               key=lambda c: timestamp(c["scheduled_ts"]), default={})
    kind = event.get("fee_type_override") or base.get("fee_type")
    multiplier = event.get("fee_multiplier_override")
    if multiplier is None:
        multiplier = base.get("fee_multiplier")
    if kind != "quadratic_with_maker_fees" or multiplier not in (.5, 1):
        raise ValueError("review unknown MLB fee schedule")
    return .07 * multiplier


def build(games, teams, markets, events, fees, candles):
    ids = Counter(g["gamePk"] for g in games)
    keys = Counter(event_key(g, teams) for g in games)
    excluded = Counter()
    rows = []
    for g in games:
        key = event_key(g, teams)
        home, away = (g["teams"][s] for s in ("home", "away"))
        h, a = (teams[t["team"]["id"]] for t in (home, away))
        ticker = f"{key}-{h}"
        if ids[g["gamePk"]] != 1 or keys[key] != 1:
            excluded["ambiguous schedule rows"] += 1
            continue
        if ticker not in markets:
            excluded["no exact home ticker"] += 1
            continue
        m, e = markets[ticker], events[key]
        scheduled = timestamp(g["gameDate"])
        local = datetime.fromtimestamp(scheduled, EASTERN)
        when = int(scheduled) - 1800
        first = timestamp(g["gameInfo"]["firstPitch"])
        close, settled = timestamp(m["close_time"]), timestamp(m["settlement_ts"])
        win = int(home["score"] > away["score"])
        suffix = local.strftime("%b %-d, %Y at %-I:%M %p %Z")
        # Use first pitch and payouts only for verification. No end-of-game
        # fields (including MLB's cumulative records) enter the predictors.
        if not (
            e["series_ticker"] == SERIES and e["event_ticker"] == m["event_ticker"] == key
            and e["mutually_exclusive"] and m["ticker"] == ticker
            and m["rules_primary"].startswith(f"If {m['yes_sub_title']} wins the ")
            and m["rules_primary"].endswith(
                f"professional baseball game originally scheduled for {suffix}, then the market resolves to Yes.")
            and m["status"] == "finalized" and m["market_type"] == "binary"
            and home["score"] != away["score"] and m["result"] == ("yes" if win else "no")
            and Decimal(m["settlement_value_dollars"]) == win
            and scheduled % 60 == 0 and timestamp(m["open_time"]) < when
            and when + 60 < first < close <= settled
        ):
            excluded["rules, payout or timing"] += 1
            continue
        sides = quotes(ticker, when, candles[ticker])
        rows.append(Game(g["gamePk"], ticker, local.date().isoformat(), when,
                         math.floor(first), math.ceil(settled), h, a, home["score"], away["score"],
                         rate_at(e, fees, when + 60),
                         *(None if p is None else float(p) for p in sides)))
    return sorted(rows, key=lambda r: (r.decision, r.ticker)), excluded


def read_games(path):
    with path.open(newline="") as file:
        for row in csv.DictReader(file, delimiter="\t"):
            for key in ("game_id", "decision", "first_pitch", "settlement", "home_runs", "away_runs"):
                row[key] = int(row[key])
            for key in ("bid", "ask", "next_bid", "next_ask", "rate"):
                row[key] = float(row[key]) if row[key] else None
            yield Game(**row)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    games, counts = build(*download(args.cache))
    if not games:
        raise ValueError("empty sample")
    with args.output.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=asdict(games[0]), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(map(asdict, games))
    print(len(games), "verified games. Excluded", dict(counts))
