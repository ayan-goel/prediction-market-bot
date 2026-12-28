import pytest
from forward import signals as s


def test_bls_uses_complete_consecutive_releases_and_strict_cuts():
    rows = [dict(year="2026", period=f"M{i:02}", value=str(100000 + i*100)) for i in range(11, 0, -1)]
    doc = dict(status="REQUEST_SUCCEEDED", Results={"series":[dict(seriesID="CES0000000001", data=rows)]})
    model = s.bls(doc, "KXPAYROLLS")
    assert model["month"] == "2026-12-01" and model["mean"] == 100000
    assert s.economic(model, "KXPAYROLLS-26DEC", 100000) < .5
    assert s.economic(model, "KXPAYROLLS-27JAN", 100000) is None
    rows.pop(2)
    with pytest.raises(ValueError):
        s.bls(doc, "KXPAYROLLS")


def test_irrelevant_older_bls_gap_does_not_drop_current_release():
    rows = [dict(year="2026", period=f"M{i:02}", value="100") for i in range(12, 0, -1)]
    rows += [dict(year="2025", period="M12", value="100"), dict(year="2025", period="M11", value="-")]
    doc = dict(status="REQUEST_SUCCEEDED", Results={"series":[dict(seriesID="CUSR0000SA0", data=rows)]})
    assert len(s.bls(doc, "KXCPI")["changes"]) == 12
