from datetime import datetime


def lineup(depth, injuries, now):
    positions = depth["depthchart"][0]["positions"]
    players = [positions[k]["athletes"][0] for k in ("pg", "sg", "sf", "pf", "c")]
    starters = {p["id"]: p["displayName"] for p in players}
    if len(starters) != 5:
        raise ValueError("ambiguous first unit")
    statuses = {}
    for r in injuries:
        at = datetime.fromisoformat(r["date"]).timestamp()
        if at <= now:
            statuses[r["athlete"]["id"]] = r["status"]
    # A first-unit absence gets greater weight than an injured reserve.
    weights = {"Out": 1, "Day-To-Day": .35, "Questionable": .5, "Doubtful": .8}
    burden = sum(weights.get(status, 0) * (1 if player in starters else .15)
                 for player, status in statuses.items())
    return dict(first_unit=starters, injuries=statuses, burden=burden)
