"""Ridge logistic basketball model. Only training needs NumPy."""

from collections import defaultdict
import csv
from datetime import date, timedelta
import json
import math
from pathlib import Path
from statistics import mean
import sys

from college.hoops import games, ratings, probability, closing


def box(team):
    stats = {s["name"]:s["displayValue"] for s in team.get("statistics",[])}
    try:
        fga,fgm,three,fta,reb = [float(stats[k]) for k in (
            "fieldGoalsAttempted","fieldGoalsMade","threePointFieldGoalsMade",
            "freeThrowsAttempted","rebounds")]
        return [(fgm+.5*three)/fga, fta/fga, reb]
    except (ValueError, KeyError, ZeroDivisionError):
        return None


def enriched(doc):
    by_id = {e["id"]:e["competitions"][0] for e in doc["events"]}
    for g in games(doc):
        c = by_id[g["id"]]
        teams = {t["homeAway"]:t for t in c["competitors"]}
        yield dict(g,home_stats=box(teams["home"]),away_stats=box(teams["away"]),
                   state=c.get("venue",{}).get("address",{}).get("state"))


def team_form(history,day):
    prior = defaultdict(list)
    # ESPN does not supply publication times for archived boxes. Purge one
    # calendar day and never use the final lineup or the target game's stats.
    limit = str(date.fromisoformat(day)-timedelta(days=1))
    for g in history:
        if g["day"] < limit and g["margin"] is not None:
            for side,opp in [("home","away"),("away","home")]:
                prior[g[side]].append((g["day"],g["state"],g[side+"_stats"],g[opp+"_stats"]))
    result = {}
    for team,rows in prior.items():
        rows.sort(key=lambda r:r[0])
        pairs = [(a,b) for _,_,a,b in rows if a and b]
        if len(pairs) < 5:
            continue
        diffs = [mean(a[i]-b[i] for a,b in pairs) for i in range(3)]
        rest = min(8,(date.fromisoformat(day)-date.fromisoformat(rows[-1][0])).days)
        result[team] = (diffs,rest,rows[-1][1])
    return result


def features(g,r,form):
    h,a = g["home"],g["away"]
    if not all(t in r and t in form for t in (h,a)):
        return None
    def team(t):
        diff,rest,last = form[t]
        # A state transition is a coarse travel proxy, not measured miles.
        return [r[t], *diff, rest, int(bool(g["state"] and last and g["state"] != last))]
    return [int(not g["neutral"])] + [x-y for x,y in zip(team(h),team(a))]


def fit(rows):
    import numpy as np
    if not rows or any(g["day"] >= "2025-02-01" for g in rows):
        raise ValueError("training season only")
    x = np.array([g["x"] for g in rows])
    y = np.array([g["margin"]>0 for g in rows],dtype=float)
    scale = x.std(axis=0)
    scale[scale==0] = 1
    # No intercept: neutral teams with identical inputs get equal odds.
    # Fixed shrinkage controls noisy box-score effects early in the season.
    z = x/scale
    w = np.zeros(z.shape[1])
    penalty = 12*np.eye(len(w))
    for _ in range(40):
        p = 1/(1+np.exp(-z@w))
        grad = z.T@(p-y)+penalty@w
        delta = np.linalg.solve((z.T*(p*(1-p)))@z+penalty,grad)
        w -= delta
        if max(abs(delta)) < 1e-9:
            return (w/scale).tolist()
    raise ValueError("fit did not converge")


def predict(x, weights):
    return 1/(1+math.exp(-sum(a*b for a,b in zip(x,weights,strict=True))))


def build(root, year, days=75):
    history = {}
    for i in range(days):
        day = date(year,11,1)+timedelta(days=i)
        doc = json.loads((root/f"{day}.json").read_bytes())
        for g in enriched(doc):
            if g["margin"] is not None:
                history[g["id"]] = g
    cache = {}
    for g in history.values():
        day = g["day"]
        if day < f"{year}-11-20" or not g["small"]:
            continue
        if day not in cache:
            cache[day] = ratings(history.values(),day),team_form(history.values(),day)
        r,form = cache[day]
        x = features(g,r,form)
        if x:
            yield dict(g,x=x,baseline=probability(r,g))


def run(root,out):
    train = list(build(root,2024))
    w = fit(train)
    print("training",len(train),"weights",w)
    predictions = []
    for g in build(root,2025):
        day = g["day"]
        if not ("2025-12-15" <= day <= "2025-12-23" or day >= "2026-01-01"):
            continue
        path = root/f"close-{g['id']}.json"
        close = closing(json.loads(path.read_bytes()))
        if close is not None:
            predictions.append(dict(day=day,id=g["id"],y=int(g["margin"]>0),baseline=g["baseline"],
                                    fitted=predict(g["x"],w),close=close))
    for month in ("2025-12","2026-01"):
        rows = [r for r in predictions if r["day"].startswith(month)]
        print(month,len(rows),{k:mean((r[k]-r["y"])**2 for r in rows)
                              for k in ("baseline","fitted","close")})
    (out/"weights.json").write_text(json.dumps(w)+"\n")
    with (out/"holdout.csv").open("w") as f:
        writer = csv.DictWriter(f,fieldnames=list(predictions[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(predictions)


if __name__ == "__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]))
