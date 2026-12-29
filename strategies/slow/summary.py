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
    return dict(pairs=len(opened),unchecked=len(opened)-len(checked),filled_sides=len(fills),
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
