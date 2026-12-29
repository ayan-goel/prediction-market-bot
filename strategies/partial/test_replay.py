from decimal import Decimal as D

from partial.replay import quote,pick,pair,taker,print_support


def leg(ticker,b,a,p,cut=1):
    return dict(ticker=ticker,ask=D(a),bid=D(b),p=p,cut=D(cut),yes=1,quote_at=60)


def test_missing_or_crossed_decision_quote_never_borrowed():
    def bar(t,b,a):
        return dict(end_period_ts=t,yes_bid=dict(close_dollars=b),yes_ask=dict(close_dollars=a))
    rows=[bar(60,".40",".43"),bar(420,".27",".28")]
    assert quote(rows,360)==(60,D(".40"),D(".43"))
    assert not quote(rows,360,0)
    assert not quote(rows,361)
    assert not quote(rows+[bar(360,".44",".44")],360)


def test_price_includes_full_fee_and_selector_ignores_future():
    assert taker(D(".50"))==D(".0175")
    a=leg("a",".46",".5",.5674)
    b=leg("b",".7",".75",.4)
    assert not pick([a])
    plan=pick([a,b])
    assert (plan[0]["side"],plan[0]["price"])==("no",D(".30"))
    assert pick([a,b|dict(yes=0,later=None)])[0]["ticker"]=="b"


def test_pair_is_directional_and_both_fees_matter():
    a=leg("a",".18",".2",.4)
    b=leg("b",".27",".32",.4,2)
    assert len(pair([a],[b]))==2
    assert not pair([a|dict(cut=D(3))],[b])
    assert not pair([a],[b|dict(bid=D(".24"))])


def test_no_block_print_or_wrong_side_or_late_print():
    row=dict(created_time="1970-01-01T00:01:01Z",ticker="A",taker_outcome_side="no",
             taker_book_side="ask",no_price_dollars=".20",is_block_trade=False,count_fp="1.00")
    order=dict(ticker="A",side="no",price=D(".20"))
    assert print_support(row,order,60)
    for change in [dict(count_fp=".99"),dict(taker_outcome_side="yes"),dict(is_block_trade=True),
                   dict(no_price_dollars=".21"),dict(created_time="1970-01-01T00:06:01Z")]:
        assert not print_support(row|change,order,60)
