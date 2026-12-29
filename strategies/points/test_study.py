from decimal import Decimal
import pytest
from points.study import evaluate, batches


def test_first_price_must_survive_exact_check_before_trade_lookup():
    def candle(t,p):
        return {"end_period_ts":t,"yes_ask":{"close_dollars":p}}
    def forbidden(*a,**kw):
        raise AssertionError("trade lookup before passing price gates")
    for cost, later, expected in [(".97",".96","too_expensive"),(".95",".96","missing_or_worse"),
                                  (".95",None,"missing_or_worse"),("1.00",".91","no_ask")]:
        r={"ticker":"T","decision":180,"close":360}
        evaluate(forbidden,r,{},[candle(180,cost),candle(240,later)])
        assert r["state"]==expected


@pytest.mark.parametrize("y",[0,1])
def test_score_corrections_are_not_filtered_and_fill_uses_original_cost(y):
    def trades(*args,**kwargs):
        return {"cursor":"","trades":[dict(ticker="T",trade_id="a",created_time="1970-01-01T00:04:01Z",
                is_block_trade=False,taker_book_side="bid",taker_outcome_side="yes",
                count_fp="1",yes_price_dollars=".90")]}
    r=dict(ticker="T",decision=180,close=360)
    m=dict(status="finalized",result="yes" if y else "no",settlement_value_dollars=str(y))
    evaluate(trades,r,m,[dict(end_period_ts=180,yes_ask={"close_dollars":".96"}),
                         dict(end_period_ts=240,yes_ask={"close_dollars":".91"})])
    assert r["printed"] and r["net"]==Decimal(y)-Decimal(".9627")


def test_no_omissions_or_api_truncation_at_batch_boundary():
    rows=[dict(ticker=str(i),decision=60*i) for i in range(135)]
    for batch in batches(rows):
        assert len(batch)*((batch[-1]["decision"]-batch[0]["decision"])//60+3)<10000
    assert [r for batch in batches(rows) for r in batch]==rows
