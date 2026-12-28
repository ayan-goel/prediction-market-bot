"""A frozen logistic adjustment to the pregame midpoint."""

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from math import log

import numpy as np

from baseball.archive import EASTERN
from baseball.sample import Game

CUTOFF = int(datetime(2026, 8, 1, tzinfo=EASTERN).timestamp())
END = int(datetime(2026, 10, 1, tzinfo=EASTERN).timestamp())


def quoted(bid, ask):
    return bid is not None and ask is not None and 0 < bid < ask < 1


@dataclass(frozen=True)
class Example:
    game: Game
    features: tuple

    @property
    def mid(self):
        return (self.game.bid + self.game.ask) / 2

    @property
    def offset(self):
        return log(self.mid / (1 - self.mid))


def form(prior, team, current):
    # The archive's final season records leak the target. Rebuild team stats
    # from earlier games, skipping even a settled doubleheader opener today.
    known = [g for g in prior if g.settlement < current.decision and g.day < current.day]
    if len(known) < 10:
        return None
    stats = []
    for size in (10, 40):
        scores = [(g.home_runs, g.away_runs) if g.home == team else (g.away_runs, g.home_runs)
                  for g in known[-size:]]
        n = len(scores)
        stats.extend((sum(a > b for a, b in scores) / n, sum(a for a, _ in scores) / n,
                      sum(b for _, b in scores) / n))
    return stats


def examples(games):
    history = defaultdict(list)
    rows = []
    ids, tickers = set(), set()
    for g in sorted(games, key=lambda x: (x.decision, x.ticker)):
        if (g.game_id in ids or g.ticker in tickers
                or not g.decision + 60 < g.first_pitch < g.settlement):
            raise ValueError("duplicate or mistimed game")
        ids.add(g.game_id)
        tickers.add(g.ticker)
        if quoted(g.bid, g.ask):
            home = form(history[g.home], g.home, g)
            away = form(history[g.away], g.away, g)
            if home is not None and away is not None:
                rows.append(Example(g, tuple(a - b for a, b in zip(home, away, strict=True))))
        # A missing exchange quote doesn't erase an official prior score.
        history[g.home].append(g)
        history[g.away].append(g)
    return rows


def split(rows):
    train = [x for x in rows if x.game.decision < CUTOFF and x.game.settlement < CUTOFF]
    test = [x for x in rows if CUTOFF <= x.game.decision < END]
    return train, test


@dataclass(frozen=True)
class Model:
    mean: np.ndarray
    scale: np.ndarray
    weights: np.ndarray

    def predict(self, x):
        features = (np.asarray(x.features) - self.mean) / self.scale
        z = x.offset + self.weights[0] + features @ self.weights[1:]
        return float(1 / (1 + np.exp(-z)))


def fit(train):
    # INVARIANT: both the scaler and weights use only pre-August settled labels.
    if not train or any(max(x.game.decision, x.game.settlement) >= CUTOFF for x in train):
        raise ValueError("expected settled development games")
    raw = np.array([x.features for x in train])
    mean, scale = raw.mean(axis=0), raw.std(axis=0)
    scale[scale == 0] = 1
    design = np.column_stack((np.ones(len(train)), (raw - mean) / scale))
    offset = np.array([x.offset for x in train])
    y = np.array([x.game.outcome for x in train])
    weights = np.zeros(design.shape[1])
    # Newton updates with fixed ridge shrinkage toward the market. Including
    # the intercept in the penalty also regularizes a home-field correction.
    penalty = 100 * np.eye(len(weights))
    for _ in range(50):
        p = 1 / (1 + np.exp(-(offset + design @ weights)))
        grad = design.T @ (p - y) + penalty @ weights
        hessian = (design.T * (p * (1 - p))) @ design + penalty
        step = np.linalg.solve(hessian, grad)
        weights -= step
        if np.max(np.abs(step)) < 1e-10:
            return Model(mean, scale, weights)
    raise ArithmeticError("logistic regression did not converge")
