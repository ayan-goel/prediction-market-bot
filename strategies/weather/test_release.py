from datetime import date
import pytest
from weather.release import published, prefix
from weather.forecasts import utc


def test_release_covers_every_hour_with_exact_cycle_only():
    day = date(2026, 7, 1)
    name = prefix(day, "gfs_global")[1]
    keys = {f"{name}{i:02d}": utc(day) + 3600 + i for i in range(32)}
    assert published(keys, day, "gfs_global", 5) == utc(day) + 3628
    assert published(keys, day, "gfs_global", 8) == utc(day) + 3631
    keys[name + "12"] = utc(day) + 9 * 3600
    assert not published(keys, day, "gfs_global", 5)
    keys.pop(name + "12")
    assert not published(keys, day, "gfs_global", 5)
    with pytest.raises(ValueError):
        prefix(day, "unknown")
