from datetime import date
from decimal import Decimal

from points.reaction import Play, opportunities, offer, fee, printed, contract

DAY=date(2026,11,23)
KEY="KXNBAPTS-26NOV23OKCIND"
TICKER=KEY+"-INDPSIAKAM43-5"


def game():
    return [Play(i,t,0,v,2,1,True,delta,43,"Pascal Siakam")
            for i,(t,v,delta) in enumerate([(1,2,2),(20,5,3),(41,7,2),(55,9,2)],1)]


def test_signal_requires_buffer_and_subsequent_evidence():
    rows = game()
    levels = {("pascalsiakam",5):(TICKER,0)}
    assert not opportunities(rows[:3],levels)
    assert opportunities(rows,levels)=={TICKER:(41,180)}
    assert not opportunities(rows,{("pascalsiakam",5):(TICKER,42)})
    assert opportunities(rows+[Play(5,200,0,9,2,1,False,0,None,None)],levels)=={TICKER:(41,180)}


def test_bad_score_and_out_of_order_updates_reject_only_unconfirmed_signals():
    rows=game()
    levels={("pascalsiakam",5):(TICKER,0)}
    for bad in (rows[3]._replace(home=20),rows[3]._replace(ts=38),
                rows[3]._replace(player_id=80),rows[3]._replace(ts=201)):
        assert not opportunities(rows[:3]+[bad],levels)
    assert opportunities(rows+[rows[3]._replace(seq=5,ts=210,home=0)],levels)=={TICKER:(41,180)}


def test_threshold_rules_and_identity():
    m=dict(ticker=TICKER,event_ticker=KEY,market_type="binary",strike_type="greater",floor_strike=4.5,
           rules_primary="If Pascal Siakam records 5+ points in the Oklahoma City vs Indiana Pro Basketball game originally scheduled for Nov 23, 2026, then the market resolves to Yes.")
    assert contract(m,DAY,KEY)==("pascalsiakam",5)
    assert not contract(m|dict(floor_strike=5.5),DAY,KEY)
    assert not contract(m|dict(rules_primary=m["rules_primary"].replace("points","rebounds")),DAY,KEY)


def test_offer_and_no_price_substitution():
    q=dict(end_period_ts=180,yes_ask={"close_dollars":".96"},yes_bid={"close_dollars":"0"})
    assert offer([q],180)==Decimal(".96")
    assert offer([q],120) is None
    assert offer([q|dict(yes_ask={"close_dollars":"1"})],180) is None
    assert fee(Decimal(".96"))==Decimal(".0027")


def test_supporting_trade_must_be_later_non_block_yes_at_limit_or_lower():
    row=dict(ticker=TICKER,trade_id="a",created_time="1970-01-01T00:04:01Z",is_block_trade=False,
             taker_book_side="bid",taker_outcome_side="yes",count_fp="1.00",yes_price_dollars=".96")
    assert printed([row],TICKER,240,Decimal(".96"))
    for override in (dict(created_time="1970-01-01T00:04:00Z"),dict(is_block_trade=True),
                     dict(taker_outcome_side="no"),dict(count_fp=".99"),dict(yes_price_dollars=".97")):
        assert not printed([row|override],TICKER,240,Decimal(".96"))


def test_delayed_non_scoring_annotation_cannot_confirm_or_reverse_points():
    a,b,c,d=game()
    note=Play(4,5,0,7,2,1,False,0,None,None)
    spec={("pascalsiakam",5):(TICKER,0)}
    assert not opportunities([a,b,c,note],spec)
    assert opportunities([a,b,c,note,d._replace(seq=5)],spec)=={TICKER:(41,180)}
