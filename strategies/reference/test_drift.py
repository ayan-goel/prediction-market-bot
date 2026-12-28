from reference.drift import gap


def test_close_is_used_only_for_ex_post_distance():
    assert gap(.4,.6,.6) > 0
    assert gap(.4,.3,.6) < 0
