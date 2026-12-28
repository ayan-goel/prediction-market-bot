"""Score a single frozen model and one delayed taker simulation, entirely offline."""

import argparse
import csv
import json
from collections import defaultdict
from datetime import date
from decimal import Decimal
from math import log
from pathlib import Path

import numpy as np

from baseball.model import examples, fit, quoted, split
from baseball.sample import read_games
from weather.pricing import CLIP, fee


def paper(g, p):
    # Choose using the decision book only. Decimal arithmetic keeps a zero
    # expected advantage from triggering a trade due to float subtraction.
    bid, ask, prob = map(lambda x: Decimal(str(x)), (g.bid, g.ask, p))
    result = dict(side="pass", price=None, filled=False, gross=0., fees=0., net=0.)
    for side, price, chance in (("yes", ask, prob), ("no", 1 - bid, 1 - prob)):
        charge = Decimal(str(fee(price, g.rate, date.fromisoformat(g.day))))
        if CLIP * (chance - price) <= charge:
            continue
        result.update(side=side, price=float(price))
        if not quoted(g.next_bid, g.next_ask):
            return result
        later = Decimal(str(g.next_ask)) if side == "yes" else 1 - Decimal(str(g.next_bid))
        if later > price:
            return result
        # A surviving quote is only a price proxy. Ignore improvement and
        # assume the entire clip executes at the original limit.
        won = g.outcome if side == "yes" else 1 - g.outcome
        gross = CLIP * (won - price)
        result.update(filled=True, gross=float(gross), fees=float(charge), net=float(gross - charge))
        return result
    return result


def intervals(ledger):
    # Resample whole dates to preserve correlation across simultaneous games.
    # Divide by sampled game count to keep the Brier estimand game-weighted.
    days = defaultdict(lambda: np.zeros(3))
    for r in ledger:
        days[r["day"]] += [1, r["model_brier"] - r["market_brier"], r["net"]]
    daily = np.array(list(days.values()))
    rng = np.random.default_rng(20261225)
    indices = rng.integers(len(days), size=(10000, len(days)))
    counts, errors, net = daily[indices].sum(axis=1).T
    return [np.quantile(series, [.025, .975]).tolist() for series in (errors / counts, net)]


def evaluate(model, test):
    if not test:
        raise ValueError("no held-out forecasts")
    ledger = []
    for x in test:
        g, p = x.game, model.predict(x)
        r = dict(day=g.day, ticker=g.ticker, outcome=g.outcome, market=x.mid, model=p)
        for name in ("market", "model"):
            prob = r[name]
            r[name + "_brier"] = (prob - g.outcome) ** 2
            r[name + "_log_loss"] = -log(prob if g.outcome else 1 - prob)
        ledger.append({**r, **paper(g, p)})
    summary = dict(games=len(test), dates=len({r["day"] for r in ledger}),
                   selected=sum(r["side"] != "pass" for r in ledger),
                   filled=sum(r["filled"] for r in ledger),
                   wins=sum(r["gross"] > 0 for r in ledger))
    for key in ("model_brier", "market_brier", "model_log_loss", "market_log_loss"):
        summary[key] = sum(r[key] for r in ledger) / len(ledger)
    for key in ("gross", "fees", "net"):
        summary[key] = round(sum(r[key] for r in ledger), 4)
    brier_ci, net_ci = intervals(ledger)
    stress = round(summary["net"] - .01 * CLIP * summary["filled"], 4)
    summary.update(brier_delta_interval=brier_ci, net_interval=net_ci, stressed_net=stress,
                   advance=brier_ci[1] < 0 and net_ci[0] > 0 and stress > 0)
    return summary, ledger


def run(sample, output):
    games = list(read_games(sample))
    train, test = split(examples(games))
    model = fit(train)
    result, ledger = evaluate(model, test)
    result.update(verified=len(games), train=len(train), weights=model.weights.tolist(),
                  mean=model.mean.tolist(), scale=model.scale.tolist())
    output.mkdir(parents=True, exist_ok=True)
    with (output / "decisions.tsv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=ledger[0], delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(ledger)
    report = json.dumps(result, indent=2, allow_nan=False)
    (output / "summary.json").write_text(report + "\n")
    print(report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sample", type=Path)
    parser.add_argument("output", type=Path)
    run(**vars(parser.parse_args()))
