from collections import Counter
import csv
from decimal import Decimal
import json
from pathlib import Path

from points.reaction import fee


def test_recorded_prices_and_latency_cannot_generate_a_paper_fill():
    root=Path(__file__).resolve().parent
    for period in ("setup","holdout"):
        totals=json.loads((root/f"{period}.json").read_bytes())
        with (root/f"{period}.csv").open() as f:
            rows=list(csv.DictReader(f))
        assert len({r["ticker"] for r in rows})==len(rows)==totals["triggers"]
        assert len({r["event"] for r in rows})==totals["games_with_trigger"]
        states=Counter(r["state"] for r in rows)
        for k,v in states.items():
            assert totals[k]==v
        for r in rows:
            decision=int(r["decision"])
            assert decision%60==0 and 120<=decision-float(r["signal"])<180
            assert (r["state"]=="closed")==(float(r["close"])<=decision)
            assert r["printed"]=="False" and not r["net"]
            if r["ask"]:
                p=Decimal(r["ask"])
                assert fee(p)==Decimal(r["fee"])
                assert 1-p-fee(p)<Decimal(".03")
