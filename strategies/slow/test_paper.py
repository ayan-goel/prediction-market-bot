from slow.paper import proposal, review, cash
from decimal import Decimal


def test_join_only_if_both_snapshots_match_and_charge_full_queue():
    q = dict(bid=.06,ask=.11,bid_size=9,ask_size=4,received=10)
    assert proposal(q,q,[]) is None
    assert proposal(q,q | dict(bid=.07,received=16),[]) is None
    d = proposal(q,q | dict(bid_size=15,received=16),[])
    assert d["bid_queue"] == 15
    assert not review(d,[(10,"no",5,Decimal(14))])["bid"]
    assert review(d,[(10,"no",5,Decimal(16))])["bid"] == 10
    assert cash(d,{"bid":10,"ask":None},1,.0175) == .939


def test_no_thin_quote_if_active_flow():
    q = dict(bid=.02,ask=.07,bid_size=2,ask_size=4,received=10)
    assert not proposal(q,q | dict(received=20),[(-2,"no",3,101)])
