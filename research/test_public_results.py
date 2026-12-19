from public_results import kalshi_result, poly_result


def test_only_final_and_matching():
    row = dict(
        ticker="ABC",
        status="finalized",
        result="yes",
        settlement_value_dollars="1.0000",
        settlement_ts="2026-12-18T20:00:00Z",
    )
    assert kalshi_result("K:ABC", row)[1] == 1
    assert not kalshi_result("K:other", row)
    assert not kalshi_result("K:ABC", dict(row, status="closed"))
    assert not kalshi_result("K:ABC", dict(row, result="no"))
    assert not kalshi_result("K:ABC", dict(row, result="scalar"))
    assert not kalshi_result("K:ABC", dict(row, settlement_ts=None))


def test_poly_token_and_winner():
    gamma = dict(
        closed=True,
        automaticallyResolved=True,
        closedTime="2026-12-18T20:00:00Z",
        conditionId="0x123",
    )
    book = dict(
        closed=True,
        condition_id="0x123",
        tokens=[
            dict(token_id="42", price=0, winner=False),
            dict(token_id="43", price=1, winner=True),
        ],
    )
    assert poly_result("P:42", gamma, book)[1] == 0
    assert not poly_result("P:44", gamma, book)
    assert not poly_result("P:42", dict(gamma, automaticallyResolved=False), book)
    assert not poly_result("P:42", gamma, dict(book, condition_id="0x456"))
    book["tokens"][0]["winner"] = True
    assert not poly_result("P:42", gamma, book)
