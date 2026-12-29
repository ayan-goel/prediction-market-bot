# Selling longshots

[Passive rule](passive.py) · [Tests](test_passive.py) · [Replay](../slow/replay.py) · [Results](../slow)

Offer YES at 10¢ or below, or equivalently offer NO at 10¢ or below when the YES bid is at least 90¢. This can risk at least 90¢ to earn at most 10¢ before fees. One adverse settlement can erase many winning trades.

Eight slow college windows qualified across the two historical scans. None produced a qualifying through-price sale. The [earlier taker test](../../reports/strategy-sweep/ideas/short_longshot.md) lost $65.23 on 788 closed entries. Continue measuring passive fills separately. There is no evidence for repeatedly crossing the spread.
