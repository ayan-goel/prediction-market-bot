"""Archive dated scoreboards and separate benchmark lines for walk-forward testing."""

from datetime import date, timedelta
from pathlib import Path
import sys

import requests

from baseball.archive import get_json
from college.hoops import slate, games, CORE


def download(root):
    session = requests.Session()
    for year in (2024,2025):
        for i in range(85):
            day = date(year,11,1)+timedelta(days=i)
            doc = get_json(session,root,str(day),slate(day))
            if day.month != 1 and not (day.month == 12 and 15 <= day.day <= 23):
                continue
            for g in games(doc):
                if g["small"] and g["margin"] is not None and g["id"].isdigit():
                    key = g["id"]
                    url = f"{CORE}/events/{key}/competitions/{key}/odds"
                    get_json(session,root,"close-"+key,url)
    print("completed history")


if __name__ == "__main__":
    download(Path(sys.argv[1]))
