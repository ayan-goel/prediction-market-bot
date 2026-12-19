from edge.lead import direction


def test_lead():
    assert direction(0.51, 0.51, 0.56, 0.5) == ("lead", "gap")
    assert direction(0.51, 0.5, 0.47, 0.47) == ("gap",)
    assert direction(0.51, None, 0.53, None) == ()
    assert direction(0.51, 0.51, 0.53, 0.49) == ("lead",)
    assert direction(0.51, 0.45, 0.55, 0.54) == ("gap",)
