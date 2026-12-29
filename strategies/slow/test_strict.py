from slow.strict import duration, evaluate


def test_price_change_cancels_both_quotes_and_never_rejoins():
    q = dict(bid=.4,ask=.45,decision=1000)
    assert duration(q, {1060:(.4,.45),1120:(.41,.45),1180:(.4,.45)}) == 120
    assert duration(q,{}) == 60
    assert evaluate(q, {1060:(.4,.45),1120:(.41,.45)}, [(121,"no",39,100)],10) == {}
    assert evaluate(q, {1060:(.4,.45),1120:(.41,.45)}, [(119,"no",39,100)],10)=={"bid":119}


def test_skipping_gaps_is_a_separate_sensitivity_not_a_carried_fill():
    q = dict(bid=.4,ask=.45,decision=1000,quote_time=1000)
    quotes = {1120:(.4,.45),1180:(.39,.45)}
    prints = [(110,"yes",46,20)]
    assert evaluate(q,quotes,prints,10,"change")=={"ask":110}
    assert not evaluate(q,quotes,prints,10,"cancel")
    assert not evaluate(q,quotes,[(180,"yes",46,20)],10,"change")
