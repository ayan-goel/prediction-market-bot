import pytest
from references import future, snapshot, cpi


def test_future():
    chart = {
        "chart": {
            "result": [
                {
                    "meta": {
                        "regularMarketPrice": 80,
                        "regularMarketTime": 900,
                        "symbol": "A",
                    }
                }
            ]
        }
    }
    assert future(chart, "A", 1000) == (80, 900)
    with pytest.raises(ValueError):
        future(chart, "B", 1000)
    with pytest.raises(ValueError):
        future(chart, "A", 5000)


def test_point_in_time():
    prices = {"K:X": (0.5, 1200, 3), "K:Y": (0.6, 1000, 4)}
    assert list(snapshot(prices, "games", 1100, {"K:X", "K:Y"})) == [
        "1100000000\t1200000000\tK:X\t0.50000000\tgames\t3\n"
    ]
    assert not list(snapshot(prices, "games", 900, set()))
    assert cpi(0.05, 0.0, 0.15) == pytest.approx(0.5)
