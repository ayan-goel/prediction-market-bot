"""Matched evaluation of NBA injury features and two-hour quote movement."""

from collections import defaultdict
import csv
import json
from math import log
from pathlib import Path
import sys

import numpy as np

from forward.nba.features import COLUMNS


def split(rows):
    complete = [r for r in rows if all(r.get(k) is not None for k in ("early","mid","late"))]
    def period(start,end):
        return [r for r in complete if start<=r["day"]<=end]
    return (period("2025-11-01","2026-02-28"),period("2026-03-01","2026-04-12"),
            period("2026-11-01","2026-12-27"))


def design(train,test,movement=False):
    def inputs(rows):
        return np.array([[r[k] for k in COLUMNS]+([r["mid"]-r["early"]] if movement else [])
                         for r in rows],dtype=float)
    x = inputs(train)
    center,scale = x.mean(axis=0),x.std(axis=0)
    scale[scale==0] = 1
    def matrix(values):
        return np.column_stack([np.ones(len(values)),(values-center)/scale])
    return matrix(x),matrix(inputs(test))


def margin_fit(train,test):
    # The point model freezes before the Kalshi season, with no lines as inputs.
    if not train or any(r["day"] >= "2025-11-01" for r in train):
        raise ValueError("point model training dates overlap")
    x,z = design(train,test)
    y = np.array([r["margin"] for r in train])
    ridge = 30*np.eye(x.shape[1])
    ridge[0,0]=0
    return (z @ np.linalg.solve(x.T@x+ridge,x.T@y)).tolist()


def correct(train,test,movement):
    # Strong zero-centered shrinkage: these public inputs are likely priced
    # already. Never allow final scores or closing quotes into the adjustment.
    if not train or any(not "2025-11-01" <= r["day"] <= "2026-02-28" for r in train):
        raise ValueError("correction dates overlap")
    x,z=design(train,test,movement)
    def offset(rows):
        return np.array([log(r["mid"]/(1-r["mid"])) for r in rows])
    base=offset(train)
    y=np.array([int(r["margin"]>0) for r in train])
    w=np.zeros(x.shape[1])
    ridge=100*np.eye(len(w))
    for _ in range(40):
        p=1/(1+np.exp(-(base+x@w)))
        grad=x.T@(p-y)+ridge@w
        step=np.linalg.solve((x.T*(p*(1-p)))@x+ridge,grad)
        w-=step
        if np.max(np.abs(step))<1e-10:
            return (1/(1+np.exp(-(offset(test)+z@w)))).tolist()
    raise ValueError("logistic correction did not converge")


def paired(rows,model,benchmark):
    daily=defaultdict(lambda:np.zeros(3))
    for r in rows:
        if r.get(model) is None or r.get(benchmark) is None:
            continue
        def loss(p):
            if benchmark=="spread":
                return abs(p-r["margin"])
            return (p-int(r["margin"]>0))**2
        daily[r["day"]]+=[1,loss(r[model]),loss(r[benchmark])]
    if not daily:
        return {"games":0}
    # Sample dates as blocks, then divide by sampled game count. Multiple
    # games exposed to the same bulletin are not independent observations.
    d=np.array(list(daily.values()))
    n,a,b=d.sum(axis=0)
    sample=np.random.default_rng(1228).integers(0,len(d),size=(10000,len(d)))
    counts,left,right=d[sample].sum(axis=1).T
    return dict(games=int(n),days=len(d),model=float(a/n),benchmark=float(b/n),
                delta=float((a-b)/n),interval=np.quantile((left-right)/counts,[.025,.975]).tolist())


def run(file,out):
    with file.open() as stream:
        rows=[{k:(v if k in ("day","ticker","id") else float(v) if v else None)
               for k,v in row.items()} for row in csv.DictReader(stream)]
    if len({r["id"] for r in rows})!=len(rows):
        raise ValueError("duplicate game")
    prior=[r for r in rows if r["day"]<"2025-11-01"]
    season=[r for r in rows if r["day"]>="2025-11-01"]
    for r,p in zip(season,margin_fit(prior,season),strict=True):
        r["margin_estimate"]=p
    train,spring,winter=split(rows)
    if not train or not spring or not winter:
        raise ValueError("missing study block")
    test=spring+winter
    for variant,move in (("injury",False),("movement",True)):
        for r,p in zip(test,correct(train,test,move),strict=True):
            r[variant]=p
    result = dict(margin_train=len(prior),margin_check=paired(season,"margin_estimate","spread"),
                  correction_train=len(train))
    for name,block in (("spring",spring),("winter",winter),("combined",test)):
        result[name]={model+"_"+bench:paired(block,model,bench)
                      for model in ("injury","movement","mid") for bench in ("mid","late","dk")
                      if model!=bench}
    report=json.dumps(result,indent=2,allow_nan=False)
    (out/"evaluation.json").write_text(report+"\n")
    with (out/"predictions.csv").open("w") as f:
        writer=csv.DictWriter(f,fieldnames=list(test[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(test)
    print("margin",result["margin_train"],result["margin_check"])
    print("train",len(train),"test",len(spring),len(winter))
    for k,v in result["combined"].items():
        print(k,v)


if __name__=="__main__":
    run(Path(sys.argv[1]),Path(sys.argv[2]))
