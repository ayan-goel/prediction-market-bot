from rewards.pool import share


def test_target_and_distance_penalty():
    assert share([(30, 998)], 1) == 0
    assert share([(30, 1000)], 1) == 0
    assert share([(30, 999)], 1) == .001
    assert share([(30, 199),(29,801)],1) == 1/600
    assert share([(30, 199),(29,801)],10) == 10/(209+791*.5)
