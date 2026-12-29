from decimal import Decimal as D

from partial.audit import verify_cash, totals


def test_one_purchase_no_complement_and_no_credit_on_missed_leg():
    q=dict(bid=".7",ask=".72",yes="0")
    d=dict(side="no",price=".30",net=".6853",fee=".0147",day="2026-12-03",supported="True",
           retained="True",event="e")
    assert verify_cash(q,d)==D(".6853")
    bad=dict(d,retained="False",supported="False")
    assert totals([d,bad])["supported"]==0


def test_cash_uses_ceiling_per_order():
    d=dict(side="yes",price=".02",fee=".0014",net="-.0214")
    assert verify_cash(dict(ask=".02",yes="0"),d)==D("-.0214")
