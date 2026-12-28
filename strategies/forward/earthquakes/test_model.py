from datetime import datetime, timezone
from forward import signals as s
from forward.test_signals import NOW


def test_usgs_ignores_future_and_skips_already_reached_levels():
    start = datetime(2026,12,1,tzinfo=timezone.utc).timestamp()
    data = [dict(properties=dict(time=t*1000, mag=m)) for t,m in
            [(start-5000, 8), (start+5000, 7.1), (NOW+9999, 9)]]
    assert s.quake(data, start, NOW+86400, 7, NOW) is None
    assert 0 < s.quake(data, start, NOW+86400, 8, NOW) < .1
