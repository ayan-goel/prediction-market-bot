from college.watch import rotation, paired


def test_no_future_line_and_pair_requires_agreement():
    assert paired(.8,.45,dict(bid=.5,ask=.52,bid_size=10,ask_size=10,received=100,ticker="X"),100) is None
    assert paired(.8,.73,dict(bid=.5,ask=.52,bid_size=10,ask_size=10,received=100,ticker="X"),100)["side"]=="yes"


def test_rotation_rejects_unfinished_game():
    assert rotation({"header":{"competitions":[{"status":{"type":{"completed":False}}}]}}, "17",100) is None
