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


def test_cancel_policy_keeps_only_hits_before_next_observed_change():
    from slow.paper import survival
    def at(t,bid):
        return dict(end_period_ts=t,yes_bid={"close_dollars":str(bid)},yes_ask={"close_dollars":".40"})
    d=dict(bid=.35,ask=.4)
    # Quoted 15s into a minute. Only the 45s boundary precedes the first fill.
    r=survival(d,1215,{"bid":87,"ask":240},[at(1260,.35),at(1320,.36)])
    assert r["change"]=={"bid":87,"ask":None}
    assert r["cancel"]==r["change"]
    assert r["five_minute"]=={"bid":87,"ask":240}
    r=survival(d,1215,{"bid":45,"ask":None},[])
    assert not r["cancel"]["bid"] and r["change"]["bid"]==45
