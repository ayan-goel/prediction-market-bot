"""Learn one weight on the earlier season. Do not infer a time for an archived opener."""

import csv
import json
from math import exp, log
from pathlib import Path
from statistics import mean
import sys

from college.fit import build, predict
from college.hoops import closing


def blend(opening, fitted, weight):
    def logit(x):
        return log(x/(1-x))
    return 1/(1+exp(-((1-weight)*logit(opening)+weight*logit(fitted))))


def learn(rows):
    if not rows or any(r["day"] >= "2025-02-01" for r in rows):
        raise ValueError("expected earlier season only")
    # Restrict the model to a minor correction. The closing price is absent
    # from this objective and is never used to determine the weight.
    def brier(w):
        return mean((blend(r["opening"],r["fitted"],w)-r["y"])**2 for r in rows)
    return min([0,.05,.10,.15,.20,.25],key=brier)


def run(root,out):
    weights = json.loads((out/"weights.json").read_bytes())
    # Hold the base model fixed. Use Jan 15-24 of the previous season, after
    # its training games, for calibration and untouched dates a year later.
    def sample(year):
        for g in build(root,year,85):
            if g["day"] < f"{year+1}-01-15":
                continue
            odds = json.loads((root/f"close-{g['id']}.json").read_bytes())
            # The ESPN archive switched pregame providers between seasons.
            provider = "58" if year == 2024 else "100"
            opening,close = closing(odds,"open",provider),closing(odds,"close",provider)
            if opening and close:
                yield dict(day=g["day"],id=g["id"],opening=opening,close=close,
                           fitted=predict(g["x"],weights),y=int(g["margin"]>0))
    train = list(sample(2024))
    weight = learn(train)
    test = list(sample(2025))
    for r in test:
        r["blend"] = blend(r["opening"],r["fitted"],weight)
    print("calibration",len(train),"weight",weight,"test",len(test))
    for key in ("opening","fitted","blend","close"):
        print(key,mean((r[key]-r["y"])**2 for r in test))
    with (out/"adjusted.csv").open("w") as f:
        w=csv.DictWriter(f,fieldnames=list(test[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(test)


if __name__ == "__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]))
