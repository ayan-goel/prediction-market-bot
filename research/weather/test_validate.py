from weather.validate import cross_check, pool_audit
from weather.study import ledger
import pytest


def test_reconciliation_rejects_revised_payout_and_late_signal():
    order = dict(
        day="2026-07-03",
        series="KXHIGHNY",
        period="holdout",
        model="nbm",
        ticker="A",
        side="yes",
        decision=100,
        entry=160,
        settlement=200,
        probability=0.5,
        price=0.3,
        fees=0.0735,
        edge=0.1853,
        spread=0.01,
        volume=10,
        price_ok=True,
        print_ok=True,
        won=True,
        capital=1.5735,
        pnl=3.4265,
    )
    records = list(ledger([order]))
    cross_check([order], records, {"A": 1})
    with pytest.raises(ValueError):
        cross_check([order], records, {"A": 0})
    with pytest.raises(ValueError):
        cross_check([dict(order, entry=99)], records, {"A": 1})
    with pytest.raises(ValueError):
        cross_check([order, order], records, {"A": 1})


def test_fit_cutoff():
    sample = dict(
        model="nbm",
        series="KXHIGHMIA",
        day="2026-07-04",
        issue=1,
        available=2,
        decision=3,
        n=60,
        bias=0.1,
        sd=2.1,
    )
    pool_audit([sample])
    with pytest.raises(ValueError):
        pool_audit([sample, dict(sample, day="2026-07-06", sd=2.11)])
    with pytest.raises(ValueError):
        pool_audit([dict(sample, available=3)])
