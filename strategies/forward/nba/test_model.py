from forward import signals as s
from forward.test_signals import NOW


def test_starter_status_changes_projection():
    depth = {"depthchart":[{"positions":{k:{"athletes":[dict(id=k, displayName=k)]}
                                     for k in ("pg","sg","sf","pf","c")}}]}
    injuries = [dict(athlete=dict(id="pg"), status="Out", date="2026-12-25T15:00Z")]
    result = s.lineup(depth, injuries, NOW)
    assert len(result["first_unit"]) == 5 and result["burden"] >= 1
    assert s.lineup(depth, [], NOW)["burden"] == 0
