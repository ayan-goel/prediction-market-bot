from datetime import date,timedelta
from decimal import Decimal as D
from pathlib import Path

import pytest

from partial.audit import load,totals,verify_cash
from partial.replay import chance,pair,pick
from partial.sources import DAILY,WEEKLY,TSA,RT,Reading,gas,weekly

ROOT=Path(__file__).resolve().parent


@pytest.mark.parametrize("period",["setup","holdout"])
def test_published_inputs_regenerate_selections_without_payout_or_later_quotes(period):
    readings={DAILY:{},"KXTSAD":{}}
    for r in load(ROOT/"readings.csv"):
        readings[r["series"]][date.fromisoformat(r["date"])]=Reading(D(r["value"]),float(r["published_by"]))
    ledger=load(ROOT/f"{period}-decisions.csv")
    quotes=load(ROOT/f"{period}-quotes.csv")
    books={}
    for s in load(ROOT/f"{period}-sources.csv"):
        day,at,series=date.fromisoformat(s["day"]),int(s["at"]),s["series"]
        if series==RT:
            assert float(s["released"])<=at-900
            inputs=dict(mean=int(s["known"]),sigma=4) if s["known"] else None
        elif series==TSA:
            inputs=weekly(day,readings["KXTSAD"],at)
        else:
            inputs=gas(day+timedelta(days=1),readings[DAILY],at)
        if inputs is None:
            assert not s["mean"] and not any(d["event"]==s["event"] for d in ledger)
            continue
        assert inputs["mean"]==pytest.approx(float(s["mean"]))
        assert inputs["sigma"]==pytest.approx(float(s["sigma"]))
        rows=[]
        for q in quotes:
            if q["event"]==s["event"] and q["ask"]:
                p=chance(inputs,series,D(q["cut"]))
                assert p==pytest.approx(float(q["p"]))
                rows.append(dict(ticker=q["ticker"],bid=D(q["bid"]),ask=D(q["ask"]),p=p,cut=D(q["cut"])))
        if series in (DAILY,WEEKLY):
            books[day,series]=rows
        selected=pick(rows)
        recorded=[d for d in ledger if d["event"]==s["event"]]
        assert len(selected)==len(recorded)
        for leg,d in zip(selected,recorded):
            assert (leg["ticker"],leg["side"])==(d["ticker"],d["side"])
            verify_cash(next(x for x in quotes if x["ticker"]==leg["ticker"]),d)
    for day,s in books:
        if s==WEEKLY:
            assert not pair(books[day,DAILY],books[day,WEEKLY])


def test_print_window_and_holdout_after_fees():
    prints={r["ticker"]:r for r in load(ROOT/"prints.csv")}
    ledger=load(ROOT/"holdout-decisions.csv")
    for d in ledger:
        if d["retained"]=="False":
            assert d["supported"]=="False"
            continue
        r=prints[d["ticker"]]
        assert (D(r["largest_trade"])>=1)==(d["supported"]=="True")
        if r["at"]:
            assert 0<float(r["at"])-float(r["check"])<=300
            assert D(r["price"])<=D(d["price"])
    for series,n,net in [(DAILY,18,-.6691),(WEEKLY,1,-.159),(RT,2,-.1595),(TSA,0,None)]:
        result=totals([d for d in ledger if d["series"]==series])
        assert result["supported"]==n and result["supported_net"]==net
