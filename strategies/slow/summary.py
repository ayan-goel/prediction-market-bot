"""Read the passive paper ledger. Reward scenarios never enter cash."""

from pathlib import Path
from statistics import mean
import json
import sys

from forward.live import Journal


def totals(rows):
    def index(kind):
        data = [r["data"] for r in rows if r["kind"]==kind]
        result = {r["ticker"]:r for r in data}
        if len(result)!=len(data):
            raise ValueError("duplicate journal event")
        return result
    opened = index("maker_open")
    checked = index("maker_check")
    settled = index("maker_settle")
    fills = [(t,side) for t,d in checked.items() for side,age in d["fills"].items() if age is not None]
    marks = [v for d in checked.values() for v in d["moves"].values()]
    # Earlier journal rows have no shadow-policy evidence. Keep them out
    # of the paired denominators rather than scoring them as missed trades.
    from slow.paper import cash
    policies={}
    for name in sorted({k for d in checked.values() for k in d.get("policies",{})}):
        group={t:d["policies"][name] for t,d in checked.items() if name in d.get("policies",{})}
        trades={t:f for t,f in group.items() if any(f.values())}
        realized=[cash(opened[t],f,settled[t]["outcome"],opened[t]["rate"])
                  for t,f in trades.items() if t in settled]
        policies[name]=dict(checked=len(group),filled_sides=sum(bool(v) for f in trades.values()
                            for v in f.values()),settled_pairs=len(realized),
                            net=round(sum(realized),4) if realized else None)
    return dict(shorter_policies=policies,pairs=len(opened),unchecked=len(opened)-len(checked),filled_sides=len(fills),
                longshot_fills=sum(opened[t]["longshot"]==s for t,s in fills),
                settled_pairs=len(settled),marked_sides=len(marks),
                mean_signed_move=mean(marks) if marks else None,
                net=round(sum(d["net"] for d in settled.values()),4) if settled else None)


if __name__=="__main__":
    path = Path(sys.argv[1])
    if not path.is_file():
        raise SystemExit("journal required")
    with Journal(path) as journal:
        print(json.dumps(totals(journal.rows),indent=2))
