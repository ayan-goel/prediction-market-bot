from decimal import Decimal
import pytest
from settlements import reconcile


def test_payoffs_and_cutoff():
    rows = [
        dict(id="K:Y", position="2", cash="-.8", pnl="-.8"),
        dict(id="P:N", position="-3", cash="1.2", pnl="-1.8"),
        dict(id="K:future", position="1", cash="-.7", pnl="-.15"),
    ]
    latest = {"K:Y": (20, 1), "P:N": (25, 0), "K:future": (50, 1)}
    result = reconcile(rows, latest, 30)
    assert [r["adjusted"] for r in result] == [
        Decimal("1.2"),
        Decimal("1.2"),
        Decimal("-.15"),
    ]
    assert result[-1]["status"] == "marked"
    assert result[1]["adjustment"] == 3
    assert result[0]["adjustment"] == 2
    with pytest.raises(ValueError):
        reconcile(rows, {"K:Y": (20, 2)}, 30)
