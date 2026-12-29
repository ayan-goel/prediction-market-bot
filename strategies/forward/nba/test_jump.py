from forward.nba.jump import safe_close


def test_require_five_minute_buffer_before_recorded_jump():
    assert safe_close(1000,1050,1600,1590)
    assert not safe_close(1000,1350,1600,1590)
    assert not safe_close(1000,1050,1600,1000)
    assert not safe_close(1000,1050,6300,1590)
