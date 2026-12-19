"""Independently rebuild positions from fills and check the native outcome accounting."""

import argparse
from math import isclose
from pathlib import Path
import json

from analysis import table


def close(a, b):
    if not isclose(a, b, abs_tol=1e-6, rel_tol=1e-9):
        raise ValueError(f"ledger mismatch {a} versus {b}")


def summarize(stats, trades, payouts, cutoff):
    # Fills are signed. Fees already reduce the ledger cash, including on short sales.
    ledger = {}
    for fill in trades:
        i = int(fill["index"])
        pos, cash, cost, _ = ledger.get(i, (0, 0, 0, 0))
        pos += fill["quantity"]
        cash -= fill["quantity"] * fill["price"] + fill["fee"]
        cost += fill["fee"]
        close(pos, fill["position"])
        close(cash, fill["cash"])
        ledger[i] = (pos, cash, cost, fill["us"])
    raw = adjusted = 0
    resolved = remaining = native = 0
    for i, s in enumerate(stats):
        pos, cash, fee, last = ledger.pop(i, (0, 0, 0, 0))
        close(fee, s["fees"])
        result = s.get("outcome", -1)
        at, payout = payouts.get(s["id"], (cutoff + 1, None))
        value = s["pnl"]
        raw += value
        if result >= 0:
            if payout != result or at > cutoff:
                raise ValueError("unverified native payout")
            close(s["position"], 0)
            close(s["cash"], cash + pos * payout)
            close(value, s["cash"])
            native += int(bool(last))
        else:
            close(pos, s["position"])
            close(cash, s["cash"])
        if at <= cutoff and abs(pos) > 1e-8:
            if payout not in (0, 1) or at < last:
                raise ValueError("invalid settlement time or price")
            value = cash + pos * payout
            resolved += 1
        elif abs(pos) > 1e-8:
            remaining += 1
        else:
            close(cash, value)
        adjusted += value
    if ledger:
        raise ValueError("unknown market in ledger")
    return dict(
        engine=raw, pnl=adjusted, resolved=resolved, remaining=remaining, native=native
    )


def evidence(paths):
    prices = {}
    for path in paths:
        for line in path.read_text().splitlines():
            key, at, value, source = line.split("\t")
            if key in prices and prices[key][1] != int(value):
                raise ValueError("conflicting result")
            if not source.startswith(
                (
                    "https://external-api.kalshi.com/trade-api/v2/markets/",
                    "https://clob.polymarket.com/markets/",
                )
            ):
                raise ValueError("invalid evidence source")
            prices[key] = (int(at), int(value))
    return prices


def check(run, paths, cutoff):
    return summarize(
        table(run / "stats.tsv"), table(run / "fills.tsv"), evidence(paths), cutoff
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("run", type=Path)
    p.add_argument("cutoff", type=int, help="UTC microseconds")
    p.add_argument("paths", type=Path, nargs="*")
    args = p.parse_args()
    print(json.dumps(check(args.run, args.paths, args.cutoff)))
