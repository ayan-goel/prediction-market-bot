from longshots.passive import side


def test_sell_only_at_the_offered_longshot_limit():
    assert side(.03,.10) == "ask"
    assert side(.90,.96) == "bid"
    assert side(.05,.11) is None
