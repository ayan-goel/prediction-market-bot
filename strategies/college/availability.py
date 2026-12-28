"""Contemporaneous player availability only. No retroactive injury reconstruction."""

import re
import time
from urllib.request import Request, urlopen

URL = "https://www.covers.com/sport/basketball/ncaab/injuries"


def slug(text):
    return re.sub("[^a-z0-9]+","-",text.casefold()).strip("-")


def parse(text):
    result = {}
    for section in re.split(r'<a id="[^"]+"></a>',text)[1:]:
        team = re.search(r"/sport/basketball/ncaab/teams/main/([a-z0-9-]+)",section)
        if not team:
            continue
        players = {}
        for row in section.split("</tr>"):
            name = re.search(r"/sport/basketball/ncaab/players/\d+/([a-z0-9-]+)",row)
            status = re.search(r"<b>(Out|Questionable|Doubtful|Probable)\b",row)
            if name and status:
                players[name[1]]=status[1]
        if players or "No injuries to report" in section:
            result[team[1]] = players
    return result


def snapshot():
    with urlopen(Request(URL,headers={"User-Agent":"prediction-market-bot/1"}),timeout=12) as response:
        data = parse(response.read(5000000).decode("utf-8"))
    return data,time.time()


def burden(players,minutes):
    # Match full name inside the same team only. No guessing from initials.
    weight = {"Out":1,"Doubtful":.8,"Questionable":.5,"Probable":.1}
    return sum(weight.get(players.get(slug(name)),0)*min(40,mins)/40 for name,mins in minutes.items())
