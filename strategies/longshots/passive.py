"""Label the short side before replay, without conditioning on the winner."""


def side(bid,ask):
    if ask <= .10:
        return "ask"
    if bid >= .90:
        return "bid"
