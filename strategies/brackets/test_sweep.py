from brackets.sweep import basket


def test_complete_complements_only():
    assert basket([(.15,.2),(.35,.4),(.25,.3)]) == ("yes", .0573)
    assert basket([(.15,.2),(.35,.4),None]) is None
    assert basket([(.3,.4),(.3,.4),(.3,.4)]) is None
