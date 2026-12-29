"""Cache an earlier bulletin for the older naming convention."""

from datetime import date,timedelta
from pathlib import Path
import sys

from forward.nba.history import NBA,cache


def run(root):
    import requests
    session=requests.Session()
    for i in range(61):
        day=date(2025,11,1)+timedelta(days=i)
        cache(session,root/"earlier"/f"{day}.pdf",f"{NBA}{day}_04PM.pdf",True)


if __name__=="__main__":
    run(Path(sys.argv[1]))
