"""Post-hoc timing audit of the closing spread, never a prediction input."""

import csv
from pathlib import Path
import sys

from forward.nba.evening import margin_fit, paired
from forward.nba.history import cache, HOOP, tip


def safe_close(schedule, snapshot, jump, commence):
    # ESPN's scheduled start often precedes the first jump ball. Leave five
    # minutes before the recorded play for clock error or delayed publication.
    return (abs(schedule-commence)<=900 and schedule-3600 <= snapshot < commence
            and snapshot+300 <= jump <= schedule+1800)


def audit(root, folder):
    import requests
    import duckdb
    source = "play_by_play_2026.parquet"
    cache(requests.Session(),root/source,HOOP+"/pbp/parquet/"+source)
    with (folder/"games.csv").open() as f:
        games=[{k:v if k in ("id","ticker","day") else float(v) if v else None
                for k,v in row.items()} for row in csv.DictReader(f)]
    train=[r for r in games if r["day"]<"2025-11-01"]
    test=[r for r in games if r["day"]>="2025-11-01"]
    checks = {str(gid):(line,tip(snap).timestamp(),tip(jump).timestamp(),tip(start).timestamp())
              for gid,line,snap,jump,start in duckdb.sql(f"""
                select c.game_id,c.home_point,c.snapshot,b.wallclock,c.commence_time
                from '{root}/close.parquet' c join '{root}/{source}' b using(game_id)
                where c.n_books>=3 and c.match_method='exact' and b.game_play_number=1
                and b.period_number=1 and b.clock_display_value='12:00'
                and b.type_text in ('Jumpball','Jump Ball') and b.wallclock is not null
              """).fetchall()}
    rows=[]
    for g,pred in zip(test,margin_fit(train,test),strict=True):
        if g["id"] in checks:
            line,snap,jump,start=checks[g["id"]]
            if safe_close(g["tip"],snap,jump,start):
                rows.append(dict(day=g["day"],id=g["id"],scheduled=g["tip"],snapshot=snap,
                                 jump=jump,predicted=pred,spread=-line,margin=g["margin"]))
    with (folder/"jump.csv").open("w") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(paired(rows,"predicted","spread"))


if __name__=="__main__":
    audit(Path(sys.argv[1]),Path(sys.argv[2]))
