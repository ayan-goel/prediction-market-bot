"""Build opposing sports legs from frozen manifests. Dollar parity assumes common grading."""

import argparse
from collections import defaultdict
from datetime import UTC, datetime
import json
from math import isfinite
from pathlib import Path
import re
from zoneinfo import ZoneInfo


NY = ZoneInfo("America/New_York")
LEAGUES = {"nba": "NBA", "nfl": "NFL", "nhl": "NHL", "cfb": "NCAAF", "cbb": "NCAAMB"}
LABEL = re.compile(
    r"(nba|nfl|nhl|cfb|cbb)-([a-z0-9]+)-([a-z0-9]+)-(\d{4}-\d\d-\d\d)"
    r"(?:-(1h-)?(spread-home|spread-away|total|team-total-[a-z0-9]+)-(\d+)pt5)?"
    r" / (.+)"
)
KINDS = {
    "GAME": ("game", "game winner"),
    "SPREAD": ("spread", "full-game spread"),
    "TOTAL": ("total", "combined final score"),
    "TEAMTOTAL": ("team_total", "one team’s final score"),
    "1HSPREAD": ("half_spread", "halftime margin"),
    "1HTOTAL": ("half_total", "combined halftime score"),
}


def catalog():
    info = {}
    for kind, (family, name) in KINDS.items():
        window = "before scheduled start" if kind.startswith("1H") else (
            "before or during the first hour after scheduled start"
        )
        for direction, cheap, rich in (
            ("k", "Kalshi", "Polymarket"),
            ("p", "Polymarket", "Kalshi"),
        ):
            info[f"cross_{family}_{direction}"] = [
                f"{cheap} may quote the {name} cheaply enough to cover both legs and fees.",
                f"Buy YES on {cheap} and matching NO on {rich} {window}.",
                "The $1 payout assumes common grading. Voids, postponements, corrections "
                "and a missed second leg can leave losses.",
                "Require independent games with net fills in both periods, matched final "
                "settlements and a margin that survives execution stress.",
            ]
    return info


def proposition(match):
    league, away, home, _, half, market, line, outcome = match.groups()
    teams = TEAMS[league]
    if away not in teams or home not in teams or away == home:
        return
    # The recorder stores only the first token. Require the exact name for the
    # slug's side even on neutral courts where venue listing orders can differ.
    if not market:
        if outcome in teams[away][1:]:
            return "GAME", teams[away][0]
        return
    if (half or market.startswith("team-total")) and league not in ("nba", "nfl"):
        return
    # A half-point line and the first winning integer describe the same score set.
    # Exclude +/-0.5 full-game spreads to avoid duplicating winner exposure.
    strike = str(int(line) + 1)
    prefix = "1H" if half else ""
    if market.startswith("spread"):
        side = away if market == "spread-away" else home
        if outcome in teams[side][1:] and (half or strike != "1"):
            return prefix + "SPREAD", teams[side][0] + strike
    elif outcome == "Over":
        if market == "total":
            return prefix + "TOTAL", strike
        side = market.removeprefix("team-total-")
        if not half and side in (away, home):
            return "TEAMTOTAL", teams[side][0] + strike


def matches(row):
    match = LABEL.fullmatch(row["label"])
    if not match or not (key := proposition(match)):
        return
    league, away, home, date = match.group(1, 2, 3, 4)
    # NFL slugs can use UTC for evening games. The contract date at Kalshi
    # is always the scheduled US Eastern date, including after midnight UTC.
    start = datetime.fromtimestamp(row["expiry"], NY)
    if date != start.date().isoformat() and not (
        league == "nfl" and date == start.astimezone(UTC).date().isoformat()
    ):
        return
    day = start.strftime("%y%b%d").upper()
    a, h = TEAMS[league][away][0], TEAMS[league][home][0]
    kind, suffix = key
    codes = TEAM_CODES[league]
    for order in (a + h, h + a):
        # NEVILL could mean NE + VILL or NEV + ILL. Totals have no
        # team suffix to disambiguate the fixture.
        splits = sum(
            order[:i] in codes and order[i:] in codes for i in range(1, len(order))
        )
        if splits != 1:
            continue
        event = day + order
        ticker = f"KX{LEAGUES[league]}{kind}-{event}-{suffix}"
        yield ticker, league + "_" + event, kind


def baskets(rows):
    kalshi = defaultdict(list)
    poly = defaultdict(list)
    earliest = {}
    for i, row in enumerate(rows):
        rate = row.get("taker")
        if row.get("main") is not True or not row.get("expiry") or rate is None:
            continue
        if not isfinite(rate) or rate < 0 or row["expiry"] < 0:
            continue
        if row["id"] == "K:" + row["label"]:
            kalshi[row["label"]].append((i, row["expiry"]))
        elif row["id"].startswith("P:"):
            for ticker, cluster, kind in matches(row):
                start = row["expiry"]
                earliest[cluster] = min(earliest.get(cluster, start), start)
                poly[ticker].append((i, start, cluster, kind))

    # Reject ambiguous joins in both directions. Never pick among duplicates
    # by quotes, volume, or whether an instrument later traded.
    by_token = defaultdict(list)
    for ticker, candidates in poly.items():
        if ticker in kalshi:
            for i, *_ in candidates:
                by_token[i].append(ticker)
    for i, tickers in by_token.items():
        if len(tickers) != 1:
            continue
        ticker = tickers[0]
        if len(kalshi[ticker]) != 1 or len(poly[ticker]) != 1:
            continue
        k, expiry = kalshi[ticker][0]
        _, start, cluster, kind = poly[ticker][0]
        # Frozen Kalshi estimates normally run three or six hours past
        # kickoff. Larger discrepancies can indicate placeholder dates.
        if not 0 < expiry - start <= 6 * 3600:
            continue
        # Gamma endDate can differ between lines after a schedule change.
        # Use the earliest listed start and never the realized finish time.
        # A shorter estimate can mean the start moved up. In that case
        # stop at the earlier implied tipoff and omit the live window.
        if expiry - start < 3 * 3600:
            cutoff = min(earliest[cluster], expiry - 3 * 3600)
        else:
            cutoff = earliest[cluster] + (0 if kind.startswith("1H") else 3600)
        family = KINDS[kind][0]
        for side, legs in (("k", f"+{k},-{i}"), ("p", f"-{k},+{i}")):
            yield (
                f"cross_{family}_{side}",
                f"{ticker}_{side}",
                cluster,
                1,
                cutoff * 1_000_000,
                legs,
            )


def write(manifest, path):
    with manifest.open(encoding="utf-8") as source, path.open("w", encoding="utf-8") as out:
        for row in baskets(map(json.loads, source)):
            print(*row, sep="\t", file=out)
    Path(str(path) + ".json").write_text(
        json.dumps(catalog(), indent=2) + "\n", encoding="utf-8"
    )


# Polymarket slug code -> Kalshi team code and accepted first-token names.
# Keep league-specific spellings explicit. Unknown names need a new rules check.
TEAMS = {
    "cbb": {
        "abchr": ("AC", "Abilene Christian Wildcats"),
        "airf": ("AFA", "Air Force Falcons"),
        "akron": ("AKR", "Akron Zips"),
        "alaam": ("AAMU", "Alabama A&M Bulldogs"),
        "alast": ("ALST", "Alabama State Hornets"),
        "albny": ("ALBY", "Albany Great Danes"),
        "applst": ("APP", "Appalachian State Mountaineers"),
        "ark": ("ARK", "Arkansas Razorbacks"),
        "arkst": ("ARST", "Arkansas State Red Wolves"),
        "arlr": ("UALR", "Little Rock Trojans"),
        "arz": ("ARIZ", "Arizona Wildcats"),
        "aubrn": ("AUB", "Auburn Tigers"),
        "ausp": ("PEAY", "Austin Peay Governors"),
        "ballst": ("BALL", "Ball State Cardinals"),
        "bayl": ("BAY", "Baylor Bears"),
        "bella": ("BELL", "Bellarmine Knights"),
        "belm": ("BEL", "Belmont Bruins"),
        "bing": ("BING", "Binghamton Bearcats"),
        "bowlgr": ("BGSU", "Bowling Green Falcons"),
        "bradly": ("BRAD", "Bradley Braves"),
        "buf": ("BUFF", "Buffalo Bulls"),
        "butl": ("BUT", "Butler Bulldogs"),
        "byu": ("BYU", "BYU Cougars"),
        "camp": ("CAMP", "Campbell Fighting Camels"),
        "cark": ("CARK", "Central Arkansas Bears"),
        "char": ("COFC", "Charleston Cougars"),
        "chat": ("CHAT", "Chattanooga Mocs"),
        "chist": ("CHS", "Chicago State Cougars"),
        "chsou": ("CHSO", "Charleston Southern Buccaneers"),
        "cin": ("CIN", "Cincinnati Bearcats"),
        "cita": ("CIT", "The Citadel Bulldogs"),
        "clmsn": ("CLEM", "Clemson Tigers"),
        "coast": ("CCAR", "Coastal Carolina Chanticleers"),
        "col": ("COLO", "Colorado Buffaloes"),
        "colst": ("CSU", "Colorado State Rams"),
        "coppst": ("COPP", "Coppin State Eagles"),
        "creigh": ("CREI", "Creighton Bluejays"),
        "csu": ("CSB", "Bakersfield Roadrunners"),
        "david": ("DAV", "Davidson Wildcats"),
        "day": ("DAY", "Dayton Flyers"),
        "den": ("DEN", "Denver Pioneers"),
        "depaul": ("DEP", "DePaul Blue Demons"),
        "drake": ("DRKE", "Drake Bulldogs"),
        "drexel": ("DREX", "Drexel Dragons"),
        "dxst": ("UTU", "Utah Tech Trailblazers"),
        "ecar": ("ECU", "East Carolina Pirates"),
        "eill": ("EIU", "Eastern Illinois Panthers"),
        "ekent": ("EKY", "Eastern Kentucky Colonels"),
        "emich": ("EMU", "Eastern Michigan Eagles"),
        "etnst": ("ETSU", "East Tennessee State Buccaneers"),
        "fl": ("FLA", "Florida Gators"),
        "flatl": ("FAU", "Florida Atlantic Owls"),
        "flgc": ("FGCU", "Florida Gulf Coast Eagles"),
        "frest": ("FRES", "Fresno State Bulldogs"),
        "furman": ("FUR", "Furman Paladins"),
        "gardwb": ("WEBB", "Gardner-Webb Runnin' Bulldogs"),
        "gas": ("GASO", "Georgia Southern Eagles"),
        "gast": ("GAST", "Georgia State Panthers"),
        "gcan": ("GC", "Grand Canyon Antelopes"),
        "george": ("GTWN", "Georgetown Hoyas"),
        "gmsn": ("GMU", "George Mason Patriots"),
        "gnzg": ("GONZ", "Gonzaga Bulldogs"),
        "gtech": ("GT", "Georgia Tech Yellow Jackets"),
        "hamp": ("HAMP", "Hampton Pirates"),
        "holy": ("HC", "Holy Cross Crusaders"),
        "hpnt": ("HP", "High Point Panthers"),
        "ill": ("ILL", "Illinois Fighting Illini"),
        "incar": ("IW", "Incarnate Word Cardinals"),
        "ind": ("IND", "Indiana Hoosiers"),
        "indst": ("INST", "Indiana State Sycamores"),
        "iona": ("IONA", "Iona Gaels"),
        "iowast": ("ISU", "Iowa State Cyclones"),
        "jac": ("LINW", "Lindenwood Lions"),
        "jax": ("JAC", "Jacksonville Dolphins"),
        "kan": ("KU", "Kansas Jayhawks"),
        "kanst": ("KSU", "Kansas State Wildcats"),
        "kenest": ("KENN", "Kennesaw State Owls"),
        "lafay": ("LAF", "Lafayette Leopards"),
        "lemyn": ("LMC", "Le Moyne Dolphins"),
        "librty": ("LIB", "Liberty Flames"),
        "lipsc": ("LIP", "Lipscomb Bisons"),
        "longwd": ("LONG", "Longwood Lancers"),
        "lou": ("LOU", "Louisville Cardinals"),
        "loulaf": ("ULL", "Louisiana-Lafayette Ragin' Cajuns"),
        "loutch": ("LT", "Louisiana Tech Bulldogs"),
        "loych": ("LCHI", "Loyola Chicago Ramblers"),
        "loymry": ("LMU", "Loyola Marymount Lions"),
        "lsu": ("LSU", "LSU Tigers"),
        "marq": ("MARQ", "Marquette Golden Eagles"),
        "marsh": ("MRSH", "Marshall Thundering Herd"),
        "mary": ("MD", "Maryland Terrapins"),
        "mdes": ("UMES", "Maryland Eastern Shore Hawks"),
        "merc": ("MER", "Mercer Bears"),
        "mhst": ("MORE", "Morehead State Eagles"),
        "miaoh": ("MOH", "Miami (OH) RedHawks"),
        "miss": ("MISS", "Ole Miss Rebels"),
        "missr": ("MIZZ", "Missouri Tigers"),
        "monm": ("MONM", "Monmouth Hawks"),
        "mont": ("MONT", "Montana Grizzlies"),
        "morgst": ("MORG", "Morgan State Bears"),
        "mrcy": ("MHU", "Mercyhurst Lakers"),
        "mspst": ("MSST", "Mississippi State Bulldogs"),
        "msrst": ("MOSU", "Missouri State Bears"),
        "mst": ("MSU", "Michigan State Spartans"),
        "msvlst": ("MVSU", "Mississippi Valley State Delta Devils"),
        "murst": ("MURR", "Murray State Racers"),
        "navy": ("NAVY", "Navy Midshipmen"),
        "ncar": ("UNC", "North Carolina Tar Heels"),
        "ncashe": ("UNCA", "UNC Asheville Bulldogs"),
        "ncg": ("UNCG", "UNCG Spartans"),
        "ncol": ("UNCO", "Northern Colorado Bears"),
        "ncst": ("NCST", "North Carolina State Wolfpack"),
        "ncw": ("UNCW", "UNCW Seahawks"),
        "neast": ("NE", "Northeastern Huskies"),
        "nevada": ("NEV", "Nevada Wolf Pack"),
        "nhvn": ("NHC", "New Haven Chargers"),
        "niagra": ("NIAG", "Niagara Purple Eagles"),
        "nichls": ("NICH", "Nicholls Colonels"),
        "nill": ("NIU", "Northern Illinois Huskies"),
        "niowa": ("UNI", "Northern Iowa Panthers"),
        "nmx": ("UNM", "New Mexico Lobos"),
        "nw": ("NW", "Northwestern Wildcats"),
        "ohio": ("OHIO", "Ohio Bobcats"),
        "ohiost": ("OSU", "Ohio State Buckeyes"),
        "okst": ("OKST", "Oklahoma State Cowboys"),
        "old": ("ODU", "Old Dominion Monarchs"),
        "oral": ("ORU", "Oral Roberts Golden Eagles"),
        "pacfc": ("PAC", "Pacific Tigers"),
        "penn": ("PENN", "Penn Quakers"),
        "pennst": ("PSU", "Penn State Nittany Lions"),
        "pepp": ("PEPP", "Pepperdine Waves"),
        "piedmo": ("PIE", "Piedmont Lions"),
        "pitt": ("PITT", "Pittsburgh Panthers"),
        "port": ("PORT", "Portland Pilots"),
        "presb": ("PRE", "Presbyterian Blue Hose"),
        "prov": ("PROV", "Providence Friars"),
        "pur": ("PUR", "Purdue Boilermakers"),
        "quin": ("QUIN", "Quinnipiac Bobcats"),
        "radf": ("RAD", "Radford Highlanders"),
        "ri": ("URI", "Rhode Island Rams"),
        "rice": ("RICE", "Rice Owls"),
        "rich": ("RICH", "Richmond Spiders"),
        "sacst": ("SAC", "Sacramento State Hornets"),
        "sala": ("USA", "South Alabama Jaguars"),
        "samf": ("SAM", "Samford Bulldogs"),
        "sc": ("SCAR", "South Carolina Gamecocks"),
        "scarst": ("SCST", "South Carolina State Bulldogs"),
        "sdak": ("SDAK", "South Dakota Coyotes"),
        "sdkst": ("SDST", "South Dakota State Jackrabbits"),
        "sdst": ("SDSU", "San Diego State Aztecs"),
        "sea": ("SEA", "Seattle Redhawks"),
        "selou": ("SELA", "Southeastern Louisiana Lions"),
        "semst": ("SEMO", "Southeast Missouri State Redhawks"),
        "seton": ("HALL", "Seton Hall Pirates"),
        "sfaus": ("SFA", "Stephen F. Austin Lumberjacks"),
        "sfl": ("USF", "South Florida Bulls"),
        "sill": ("SIU", "Southern Illinois Salukis"),
        "siue": ("SIUE", "SIUE Cougars"),
        "sjst": ("SJSU", "San Jose State Spartans"),
        "smho": ("SHSU", "Sam Houston Bearkats"),
        "smu": ("SMU", "SMU Mustangs"),
        "south": ("SOU", "Southern Jaguars"),
        "stan": ("STAN", "Stanford Cardinal"),
        "stbon": ("SBON", "St. Bonaventure Bonnies"),
        "stbr": ("STON", "Stony Brook Seawolves"),
        "stetsn": ("STET", "Stetson Hatters"),
        "stjoe": ("JOES", "Saint Joseph's Hawks"),
        "stjohn": ("SJU", "St. John's Red Storm"),
        "stmry": ("SMC", "Saint Mary's Gaels"),
        "stnh": ("STNH", "Stonehill Skyhawks"),
        "stpete": ("SPC", "Saint Peter's Peacocks"),
        "syra": ("SYR", "Syracuse Orange"),
        "tarl": ("TARL", "Tarleton State Texans"),
        "tcu": ("TCU", "TCU Horned Frogs"),
        "templ": ("TEM", "Temple Owls"),
        "tenst": ("TNST", "Tennessee State Tigers"),
        "tentch": ("TNTC", "Tennessee Tech Golden Eagles"),
        "toccoa": ("TFC", "Toccoa Falls Eagles"),
        "tows": ("TOWS", "Towson Tigers"),
        "troy": ("TROY", "Troy Trojans"),
        "tulane": ("TULN", "Tulane Green Wave"),
        "tulsa": ("TLSA", "Tulsa Golden Hurricane"),
        "txamc": ("ETAM", "East Texas A&M Lions"),
        "txs": ("TXSO", "Texas Southern Tigers"),
        "txst": ("TXST", "Texas State Bobcats"),
        "ucf": ("UCF", "UCF Knights"),
        "ucirv": ("UCI", "UC Irvine Anteaters"),
        "ucla": ("UCLA", "UCLA Bruins"),
        "ucrvs": ("UCRV", "UC Riverside Highlanders"),
        "uk": ("UK", "Kentucky Wildcats"),
        "umass": ("MASS", "Massachusetts Minutemen"),
        "umkc": ("UMKC", "Kansas City Roos"),
        "unlv": ("UNLV", "UNLV Runnin' Rebels"),
        "usc": ("USC", "USC Trojans"),
        "uscb": ("UCSB", "UC Santa Barbara Gauchos"),
        "usi": ("USI", "Southern Indiana Screaming Eagles"),
        "utah": ("UTAH", "Utah Utes"),
        "utahst": ("USU", "Utah State Aggies"),
        "utrgv": ("UTRGV", "Texas-Rio Grande Valley Vaqueros"),
        "uwf": ("UWFL", "West Florida Argonauts"),
        "uwg": ("UWGA", "West Georgia Wolves"),
        "valp": ("VALP", "Valparaiso Beacons"),
        "vand": ("VAN", "Vanderbilt Commodores"),
        "vcu": ("VCU", "VCU Rams"),
        "vill": ("VILL", "Villanova Wildcats"),
        "vtech": ("VT", "Virginia Tech Hokies"),
        "wake": ("WAKE", "Wake Forest Demon Deacons"),
        "wash": ("WASH", "Washington Huskies"),
        "washst": ("WSU", "Washington State Cougars"),
        "wcar": ("WCU", "Western Carolina Catamounts"),
        "webst": ("WEB", "Weber State Wildcats"),
        "wichst": ("WICH", "Wichita State Shockers"),
        "wisc": ("WIS", "Wisconsin Badgers"),
        "wm": ("WM", "William & Mary Tribe"),
        "woff": ("WOF", "Wofford Terriers"),
        "wrght": ("WRST", "Wright State Raiders"),
        "wvir": ("WVU", "West Virginia Mountaineers"),
        "wyom": ("WYO", "Wyoming Cowboys"),
        "xav": ("XAV", "Xavier Musketeers"),
    },
    "cfb": {
        "airf": ("AFA", "Air Force"),
        "ala": ("ALA", "Alabama"),
        "applst": ("APP", "Appalachian State"),
        "army": ("ARMY", "Army"),
        "arz": ("ARIZ", "Arizona"),
        "arzst": ("ASU", "Arizona State"),
        "boise": ("BSU", "Boise State"),
        "byu": ("BYU", "BYU"),
        "cin": ("CIN", "Cincinnati"),
        "clmsn": ("CLEM", "Clemson"),
        "cmich": ("CMU", "Central Michigan"),
        "del": ("DEL", "Delaware"),
        "duke": ("DUKE", "Duke"),
        "ecar": ("ECU", "East Carolina"),
        "flatl": ("FAU", "Florida Atlantic"),
        "gas": ("GASO", "Georgia Southern"),
        "hou": ("HOU", "Houston"),
        "ill": ("ILL", "Illinois"),
        "ind": ("IND", "Indiana"),
        "iowa": ("IOWA", "Iowa"),
        "jaxst": ("JVST", "Jacksonville State"),
        "jmad": ("JMU", "James Madison"),
        "librty": ("LIB", "Liberty"),
        "loulaf": ("ULL", "Louisiana"),
        "marsh": ("MRSH", "Marshall"),
        "mia": ("MIA", "Miami (FL)"),
        "miaoh": ("MOH", "Miami (OH)"),
        "minnst": ("MINN", "Minnesota"),
        "monst": ("MTST", "Montana State"),
        "mtnst": ("MTU", "Middle Tennessee"),
        "ncar": ("UNC", "North Carolina"),
        "nmx": ("UNM", "New Mexico"),
        "nw": ("NW", "Northwestern"),
        "okst": ("OKST", "Oklahoma State"),
        "ore": ("ORE", "Oregon"),
        "oregst": ("ORST", "Oregon State"),
        "pennst": ("PSU", "Penn State"),
        "pitt": ("PITT", "Pittsburgh"),
        "sc": ("SCAR", "South Carolina"),
        "sdak": ("SDAK", "South Dakota"),
        "sdkst": ("SDST", "South Dakota State"),
        "sdst": ("SDSU", "San Diego State"),
        "sfaus": ("SFA", "Stephen F. Austin"),
        "stan": ("STAN", "Stanford"),
        "tenn": ("TENN", "Tennessee"),
        "toledo": ("TOL", "Toledo"),
        "tulane": ("TULN", "Tulane"),
        "tx": ("TEX", "Texas"),
        "txst": ("TXST", "Texas State"),
        "txtech": ("TTU", "Texas Tech"),
        "ucf": ("UCF", "UCF"),
        "uconn": ("CONN", "UConn"),
        "uk": ("UK", "Kentucky"),
        "unlv": ("UNLV", "UNLV"),
        "utsa": ("UTSA", "UTSA"),
        "vir": ("UVA", "Virginia"),
        "vtech": ("VT", "Virginia Tech"),
        "wash": ("WASH", "Washington"),
        "wmich": ("WMU", "Western Michigan"),
        "wyom": ("WYO", "Wyoming"),
    },
    "nba": {
        "atl": ("ATL", "Hawks"),
        "bkn": ("BKN", "Nets"),
        "bos": ("BOS", "Celtics"),
        "cha": ("CHA", "Hornets"),
        "chi": ("CHI", "Bulls"),
        "cle": ("CLE", "Cavaliers"),
        "dal": ("DAL", "Mavericks"),
        "den": ("DEN", "Nuggets"),
        "det": ("DET", "Pistons"),
        "gsw": ("GSW", "Warriors"),
        "hou": ("HOU", "Rockets"),
        "ind": ("IND", "Pacers"),
        "lac": ("LAC", "Clippers"),
        "lal": ("LAL", "Lakers"),
        "mem": ("MEM", "Grizzlies"),
        "mia": ("MIA", "Heat"),
        "mil": ("MIL", "Bucks"),
        "min": ("MIN", "Timberwolves"),
        "nop": ("NOP", "Pelicans"),
        "nyk": ("NYK", "Knicks"),
        "okc": ("OKC", "Thunder"),
        "orl": ("ORL", "Magic"),
        "phi": ("PHI", "76ers"),
        "phx": ("PHX", "Suns"),
        "por": ("POR", "Trail Blazers"),
        "sac": ("SAC", "Kings"),
        "sas": ("SAS", "Spurs"),
        "tor": ("TOR", "Raptors"),
        "uta": ("UTA", "Jazz"),
        "was": ("WAS", "Wizards"),
    },
    "nfl": {
        "ari": ("ARI", "Cardinals"),
        "atl": ("ATL", "Falcons"),
        "bal": ("BAL", "Ravens"),
        "buf": ("BUF", "Bills"),
        "car": ("CAR", "Panthers"),
        "chi": ("CHI", "Bears"),
        "cin": ("CIN", "Bengals"),
        "cle": ("CLE", "Browns"),
        "dal": ("DAL", "Cowboys"),
        "den": ("DEN", "Broncos"),
        "det": ("DET", "Lions"),
        "gb": ("GB", "Packers"),
        "hou": ("HOU", "Texans"),
        "ind": ("IND", "Colts"),
        "jax": ("JAC", "Jaguars"),
        "kc": ("KC", "Chiefs"),
        "la": ("LAR", "Rams"),
        "lac": ("LAC", "Chargers"),
        "lv": ("LV", "Raiders"),
        "mia": ("MIA", "Dolphins"),
        "min": ("MIN", "Vikings"),
        "ne": ("NE", "Patriots"),
        "no": ("NO", "Saints"),
        "nyg": ("NYG", "Giants"),
        "nyj": ("NYJ", "Jets"),
        "phi": ("PHI", "Eagles"),
        "pit": ("PIT", "Steelers"),
        "sea": ("SEA", "Seahawks"),
        "sf": ("SF", "49ers"),
        "tb": ("TB", "Buccaneers"),
        "ten": ("TEN", "Titans"),
        "was": ("WAS", "Commanders"),
    },
    "nhl": {
        "ana": ("ANA", "Anaheim Ducks", "Ducks"),
        "bos": ("BOS", "Boston Bruins"),
        "buf": ("BUF", "Buffalo Sabres", "Sabres"),
        "cal": ("CGY", "Calgary Flames"),
        "car": ("CAR", "Carolina Hurricanes", "Hurricanes"),
        "cbj": ("CBJ", "Columbus Blue Jackets"),
        "chi": ("CHI", "Blackhawks", "Chicago Blackhawks"),
        "col": ("COL", "Avalanche", "Colorado Avalanche"),
        "dal": ("DAL", "Dallas Stars"),
        "det": ("DET", "Detroit Red Wings", "Red Wings"),
        "edm": ("EDM", "Edmonton Oilers"),
        "fla": ("FLA", "Florida Panthers"),
        "lak": ("LA", "Los Angeles Kings"),
        "las": ("VGK", "Golden Knights", "Vegas Golden Knights"),
        "min": ("MIN", "Minnesota Wild", "Wild"),
        "mon": ("MTL", "Canadiens", "Montreal Canadiens"),
        "nj": ("NJ", "New Jersey Devils"),
        "nsh": ("NSH", "Nashville Predators", "Predators"),
        "nyi": ("NYI", "Islanders", "New York Islanders"),
        "nyr": ("NYR", "New York Rangers", "Rangers"),
        "ott": ("OTT", "Ottawa Senators", "Senators"),
        "phi": ("PHI", "Flyers", "Philadelphia Flyers"),
        "pit": ("PIT", "Penguins", "Pittsburgh Penguins"),
        "sea": ("SEA", "Kraken", "Seattle Kraken"),
        "sj": ("SJ", "San Jose Sharks"),
        "stl": ("STL", "St. Louis Blues"),
        "tb": ("TB", "Tampa Bay Lightning"),
        "tor": ("TOR", "Toronto Maple Leafs"),
        "utah": ("UTA", "Utah"),
        "van": ("VAN", "Vancouver Canucks"),
        "wpg": ("WPG", "Winnipeg Jets"),
        "wsh": ("WSH", "Washington Capitals"),
    },
}


TEAM_CODES = {
    league: {team[0] for team in teams.values()} for league, teams in TEAMS.items()
}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    write(args.manifest, args.output)
