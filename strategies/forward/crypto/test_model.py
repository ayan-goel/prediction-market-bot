import pytest
from forward import signals as s
from forward.test_signals import NOW


def test_crypto_uses_only_completed_hourly_returns():
    rows = [[NOW-3600*i, 0, 0, 0, 100+i] for i in range(169)]
    vol = s.volatility(rows, NOW)
    rows[0][-1] = 50000
    assert vol == s.volatility(rows, NOW)
    rows.pop(50)
    with pytest.raises(ValueError):
        s.volatility(rows, NOW)


def test_hourly_gap_is_not_a_multi_hour_return():
    rows = [[NOW-3600*i, 0, 0, 0, 100 if i < 50 else 200] for i in range(180) if i != 50]
    assert s.volatility(rows, NOW) == 0
