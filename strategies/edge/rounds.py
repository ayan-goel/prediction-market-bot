"""Training-only follow-up rules and a family-wise sign test."""

import argparse
import json
from math import exp, lgamma, log
from pathlib import Path
from edge.runner import run, SPECS


def sign_test(profits, family_size):
    # Exact one-sided binomial tail on nonzero stressed cluster results. Compute the
    # upper tail directly rather than subtracting nearly equal probabilities.
    n = sum(abs(v) > 1e-9 for v in profits)
    k = sum(v > 1e-9 for v in profits)
    if not n or k <= n / 2:
        return 1.0
    term = exp(lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1) - n * log(2))
    total = term
    for i in range(k, n):
        term *= (n - i) / (i + 1)
        total += term
    return min(1.0, total * family_size)


def next_round(training, descriptions, number):
    keys = [
        k
        for k, v in training.items()
        if k in descriptions
        and v["closed"] >= 30
        and v["clusters"] >= 10
        and v["net"] > 0
        and (number == 2 or v["floor"] > 0)
    ]
    keys.sort(key=lambda k: (-training[k]["stress"] / training[k]["units"], k))
    if number == 2:
        tests = {
            "deep": (
                "require at least 25 units at both touches",
                lambda r: min(r["bq"], r["aq"]) >= 25,
            ),
            "tight": (
                "require a spread no wider than 1¢ and two-way prints",
                lambda r: r["spread"] <= 0.0100000001 and min(r["buy"], r["sell"]) > 0,
            ),
        }
    elif number == 3:
        tests = {
            "k": ("restrict to Kalshi", lambda r: r["venue"] == "K"),
            "p": ("restrict to Polymarket", lambda r: r["venue"] == "P"),
        }
    else:
        raise ValueError("unknown round")
    parents = set(keys[: 6 if number == 2 else 1])
    descriptions_out = {}
    for key in sorted(parents):
        hypothesis, method, caveat, change = descriptions[key]
        for slug, (label, _) in tests.items():
            descriptions_out[key + "__" + slug] = (
                hypothesis,
                method + " Also " + label + ".",
                caveat,
                change,
            )

    def generate(row, ideas):
        for key, side, style in ideas:
            if key in parents:
                for slug, (_, qualifies) in tests.items():
                    if qualifies(row):
                        yield key + "__" + slug, side, style

    return descriptions_out, generate


def execute(archive, root, split, cutoff, number, refs):
    first, filters = next_round(
        json.loads((archive / "train-trials/results.json").read_text()), SPECS, 2
    )
    if number == 3:
        metadata, third = next_round(
            json.loads((archive / "train-r2/results.json").read_text()), first, 3
        )

        def additional(row, ideas):
            return third(row, list(filters(row, ideas)))
    else:
        metadata, additional = first, filters
    print("Training-selected", sorted(metadata), flush=True)
    output = archive / f"{split}-r{number}"
    if metadata:
        run(
            root,
            archive / (split + ".gz"),
            output,
            [archive / "K.tsv", archive / "P.tsv"],
            refs,
            cutoff,
            metadata,
            extra=additional,
        )
    else:
        output.mkdir()
        (output / "results.json").write_text("{}")
    (output / "specs.json").write_text(json.dumps(metadata, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("archive", type=Path)
    p.add_argument("root", type=Path)
    p.add_argument("split", choices=["train", "holdout"])
    p.add_argument("cutoff", type=int)
    p.add_argument("number", type=int, choices=[2, 3])
    p.add_argument("refs", type=Path, nargs="*")
    execute(**vars(p.parse_args()))
