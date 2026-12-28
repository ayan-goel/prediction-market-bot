"""Verify public binary market outcomes without a trading client or account credentials."""

import argparse
import csv
from datetime import datetime
from decimal import Decimal
import json
from pathlib import Path
import re
import time

import requests

BASE = "https://external-api.kalshi.com/trade-api/v2/markets"
GAMMA = "https://gamma-api.polymarket.com/markets"
CLOB = "https://clob.polymarket.com/markets/"


def verified(at, payout, source):
    if not at:
        return None
    dt = datetime.fromisoformat(at)
    if not dt.tzinfo or dt.timestamp() <= 0 or dt.timestamp() > time.time():
        return None
    return round(dt.timestamp() * 1e6), payout, source


def kalshi_result(key, m):
    ticker = m.get("ticker")
    if not ticker or key != "K:" + ticker or m.get("status") != "finalized":
        return None
    outcome = {"yes": 1, "no": 0}.get(m.get("result"))
    if (
        outcome is None
        or not m.get("settlement_value_dollars")
        or Decimal(m["settlement_value_dollars"]) != outcome
    ):
        return None
    return verified(m.get("settlement_ts"), outcome, BASE + "/" + ticker)


def poly_result(key, gamma, book):
    # A closed book can still be disputed. Require resolution metadata plus matching
    # binary winner flags and token prices on the independent CLOB market response.
    if (
        not gamma.get("closed")
        or not book.get("closed")
        or not (
            gamma.get("automaticallyResolved")
            or gamma.get("umaResolutionStatus") == "resolved"
        )
    ):
        return None
    if gamma["conditionId"] != book.get("condition_id"):
        return None
    tokens = book["tokens"]
    if (
        len(tokens) != 2
        or len({t["token_id"] for t in tokens}) != 2
        or sorted(t["price"] for t in tokens) != [0, 1]
    ):
        return None
    if any(t.get("winner") is not bool(t["price"]) for t in tokens):
        return None
    for t in tokens:
        if "P:" + t["token_id"] == key:
            return verified(
                gamma.get("closedTime"), int(t["price"]), CLOB + gamma["conditionId"]
            )


def query(session, rows):
    # Only these public market GETs are allowed. Prevent credentials or redirects from
    # reaching any URL supplied by a remote record.
    def get(url, **kwargs):
        response = session.get(url, timeout=8, allow_redirects=False, params=kwargs)
        response.raise_for_status()
        return response.json()

    tickers = [k[2:] for k in rows if k.startswith("K:")]
    for offset in range(0, len(tickers), 40):
        ids = tickers[offset : offset + 40]
        batch = get(BASE, tickers=",".join(ids), limit=100)["markets"]
        for m in batch:
            if m["ticker"] not in ids:
                continue
            key = "K:" + m["ticker"]
            if r := kalshi_result(key, m):
                yield (key, *r)
        time.sleep(0.32)
    for key, label in rows.items():
        if not key.startswith("P:"):
            continue
        slug = label.split(" / ")[0]
        for market in get(GAMMA, closed="true", slug=slug):
            condition = market["conditionId"]
            if market["slug"] != slug or not re.fullmatch(
                "0x[0-9a-fA-F]{64}", condition
            ):
                continue
            if r := poly_result(key, market, get(CLOB + condition)):
                yield (key, *r)
        time.sleep(0.15)


def refresh(root, manifest):
    # The last inventory per market suffices even with partial fills. A missing public
    # result leaves its previous mark intact and is retried at the next check.
    ledger = root / "fills.tsv"
    if not ledger.exists():
        return
    with ledger.open() as f:
        positions = {
            int(r["index"]): float(r["position"])
            for r in csv.DictReader(f, delimiter="\t")
            if r.get("position")
        }
    held = {idx for idx, pos in positions.items() if abs(pos) > 1e-8}
    if not held:
        return
    with manifest.open() as f:
        marked = [json.loads(line) for i, line in enumerate(f) if i in held]
    output = root / "verified.tsv"
    seen = (
        {line.split("\t")[0] for line in output.read_text().splitlines()}
        if output.exists()
        else set()
    )
    pending = {r["id"]: r["label"] for r in marked if r["id"] not in seen}
    with requests.Session() as session, output.open("a") as out:
        for result in query(session, pending):
            print(*result, sep="\t", file=out, flush=True)


if __name__ == "__main__":
    from forward.deadline import arm
    arm()
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    refresh(args.root, args.manifest)
