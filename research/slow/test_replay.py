from slow.replay import execute, maker_fee


def test_strict_cross_and_queue():
    at = (5, "no", 25, 15)
    cross = (6, "no", 24, 1)
    assert execute([at], 25, "no", 10) is None
    assert execute([cross], 25, "no", 10) is None
    assert execute([at, cross], 25, "no", 10) == 6
    assert execute([at, (7,"yes",24,100)],25,"no",10) is None
    assert execute([(1,"yes",80,500),(6,"yes",81,1)],80,"yes",10) is None
    assert execute([(6,"yes",81,11)],80,"yes",10) == 6
    assert execute([at, (3601,"no",24,100)],25,"no",10) is None


def test_fee_rounded_up():
    assert maker_fee(50) == .0044
