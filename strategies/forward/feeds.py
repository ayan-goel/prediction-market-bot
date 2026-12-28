"""Public source adapters for the forward journal. All time filters use receipt time."""

from collections import Counter
from datetime import date, datetime, timedelta, timezone
import math
import time
from urllib.request import Request, urlopen
from xml.etree.ElementTree import ParseError
from zoneinfo import ZoneInfo

if __package__:
    from . import live, signals as s
else:
    import live
    import signals as s

NY = ZoneInfo("America/New_York")
UTC = timezone.utc
ESPN = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba"
ALIASES = {"GS": "GSW", "NO": "NOP", "NY": "NYK", "SA": "SAS", "UTAH": "UTA",
           "WSH": "WAS", "PHO": "PHX"}
COINS = {"KXBTCD": ("BTC", "Bitcoin", "BRTI"), "KXETHD": ("ETH", "Ethereum", "ERTI")}
CATEGORIES = {
    "KXNBAGAME": "sports", "KXTRUMPADMINLEAVE": "politics", "KXNYTHEAD": "news",
    "KXCPI": "economics", "KXPAYROLLS": "economics", "KXTOPSONG": "entertainment",
    "KXBTCD": "crypto", "KXETHD": "crypto", "KXBIGGESTQUAKEMONTH": "earthquakes",
}
ERRORS = (OSError, ValueError, TypeError, KeyError, IndexError, ArithmeticError, ParseError)


def eligible(m, now):
    return (m["market_type"] == "binary" and m["status"] == "active" and m["result"] == ""
            and 0 <= float(m["volume_24h_fp"]) <= 1000
            and live.stamp(m["open_time"]) <= now < live.stamp(m["close_time"]) - 3600
            and 0 < float(m["yes_bid_dollars"]) < float(m["yes_ask_dollars"]) < 1)


def games(events, now):
    out = {}
    for g in events:
        start = live.stamp(g["date"])
        if g["status"]["type"]["state"] != "pre" or not 1800 < start - now <= 48*3600:
            continue
        sides = {t["homeAway"]: t for t in g["competitions"][0]["competitors"]}
        codes = [sides[k]["team"]["abbreviation"] for k in ("away", "home")]
        away, home = [ALIASES.get(c,c) for c in codes]
        day = datetime.fromtimestamp(start, NY).date()
        key = f"KXNBAGAME-{day:%y%b%d}{away}{home}".upper()
        if key in out:
            raise ValueError("ambiguous NBA matchup")
        out[key] = dict(id=g["id"], start=start, home=home, away=away,
                        home_id=sides["home"]["id"], away_id=sides["away"]["id"])
    return out


def basketball(game, fetch):
    doc = fetch(f"{ESPN}/summary?event={game['id']}")
    h = doc["header"]
    c = h["competitions"][0]
    if (h["id"] != game["id"] or c["status"]["type"]["state"] != "pre"
            or live.stamp(c["date"]) != game["start"]):
        raise ValueError("game changed")
    injuries = {t["team"]["id"]: t["injuries"] for t in doc["injuries"]}
    units = {}
    for side in ("home", "away"):
        team = game[side+"_id"]
        if doc["predictor"][side+"Team"]["id"] != team or not str(team).isdigit():
            raise ValueError("team mismatch")
        depth = fetch(f"{ESPN}/teams/{team}/depthcharts")
        units[side] = s.lineup(depth, injuries.get(team, []), time.time())
    base = float(doc["predictor"]["homeTeam"]["gameProjection"])/100
    # ESPN may already price injuries. Bound the added adjustment to 4 points.
    adjust = .015 * (units["away"]["burden"] - units["home"]["burden"])
    p = min(.99, max(.01, base + max(-.04, min(.04, adjust))))
    return dict(game=game, projected=units, base=base, home_probability=p)


def sports(m, key, model):
    game = model["game"]
    day = datetime.fromtimestamp(game["start"], NY)
    suffix = f"Pro Basketball game originally scheduled for {day:%b} {day.day}, {day.year}, then the market resolves to Yes."
    if (m["rules_primary"].startswith(f"If {m['yes_sub_title']} wins the ")
            and m["rules_primary"].endswith(suffix) and game["start"] > time.time() + 1800):
        for side in ("home", "away"):
            if m["ticker"] == key+"-"+game[side]:
                p = model["home_probability"]
                return p if side == "home" else 1-p


def macro(m, key, model):
    cut = m["floor_strike"]
    if m["strike_type"] != "greater":
        return None
    month = date.fromisoformat(model["month"]).strftime("%B %Y")
    if model["series"] == "KXCPI":
        rule = (f"If the Consumer Price Index (CPI) increases by more than {cut:.1f}% in {month}, "
                "as reported to one decimal place, then the market resolves to Yes.")
    else:
        rule = (f"If the increase in total non-farm payroll employment is above {cut:,} as reported "
                f"by the Bureau of Labor Statistics Monthly Employment Situation Report for the month "
                f"of {month}, then the market resolves to Yes.")
    if m["rules_primary"] == rule:
        return s.economic(model, key, cut)


def coin(m, series, model, now):
    _, name, index = COINS[series]
    cut = m["floor_strike"]
    close = live.stamp(m["close_time"])
    day = datetime.fromtimestamp(close, NY)
    hour = day.strftime("%-I %p %Z")
    rule = (f"If the simple average of the sixty seconds of CF Benchmarks' {name} Real-Time Index "
            f"({index}) before {hour} is above {cut} at {hour} on {day:%b} {day.day}, {day.year}, "
            "then the market resolves to Yes.")
    if m["strike_type"] == "greater" and m["rules_primary"] == rule:
        return s.crypto(model["spot"], model["sigma"], (close-now)/3600, cut)


def quake(m, doc, now):
    threshold = m["floor_strike"]
    end = datetime.fromtimestamp(live.stamp(m["close_time"]), UTC)
    start = end.replace(day=1, hour=0, minute=0, second=0)
    rule = (f"If the highest USGS-reported earthquake magnitude worldwide during {start:%Y-%m-%d %T} "
            f"UTC through {end:%Y-%m-%d %T} UTC (inclusive) is {threshold:.1f} or higher, "
            "then the market resolves to Yes.")
    if threshold >= 6.6 and m["strike_type"] == "greater_or_equal" and m["rules_primary"] == rule:
        return s.quake(doc["features"], start.timestamp(), end.timestamp(), threshold, now)


def chart(m, model):
    day = datetime.strptime(m["event_ticker"].split("-")[1], "%y%b%d")
    name = m["yes_sub_title"]
    rule = (f"If {name} is #1 on the Billboard Hot 100  chart for the Week of {day:%b} "
            f"{day.day}, {day.year}, then the market resolves to Yes.")
    rank = model["ranks"].get(s.title(name))
    if rank and m["rules_primary"] == rule:
        # Split mass over all returned chart entries plus an unobserved field.
        # Repeated titles cannot be assigned to one artist by title alone.
        return rank**-1.2 / model["normalizer"]


def headlines(m, series, model, now, mid):
    if series == "KXNYTHEAD":
        month = datetime.strptime(m["event_ticker"].split("-")[1], "%y%b")
        rule = (f"If the number of New York Times front page banner headlines is at least "
                f"{m['floor_strike']} in {month:%b %Y}, then the market resolves to Yes.")
        if m["rules_primary"] == rule and m["strike_type"] == "greater_or_equal":
            # Online political prominence is only a proxy for print layout.
            tilt = .6 * (model["share"] - .2)
            return mid / (mid + (1-mid)*math.exp(-tilt))
    else:
        name = m["yes_sub_title"]
        year = datetime.fromtimestamp(live.stamp(m["close_time"]), NY).year
        until = datetime(year, 1, 1, tzinfo=NY).timestamp()
        if (m["rules_primary"].startswith(f"If {name} leaves as ")
                and m["rules_primary"].endswith(f"before {year} (ET), then the market resolves to Yes.")
                and 0 < until - now <= 366*86400):
            # Annual departure hazard is a fixed hypothesis, not an observed rate.
            hazard = .20 * math.exp(model["pressure"][name])
            return -math.expm1(-hazard * (until-now)/(365*86400))


class Sources:
    """Keep one cycle's public observations and their receipt times together."""

    def __init__(self):
        self.cache = {}
        self.times = {}

    def fetch(self, url):
        if url not in self.cache:
            self.cache[url] = live.get(url)
        data, at = self.cache[url]
        self.times[url] = at
        return data

    def rss(self, section):
        url = f"https://rss.nytimes.com/services/xml/rss/nyt/{section}.xml"
        if url not in self.cache:
            with urlopen(Request(url, headers={"User-Agent": "prediction-market-bot/1"}), timeout=12) as r:
                xml = r.read(1_000_000)
            now = time.time()
            self.cache[url] = s.news(xml, now), now
        items, at = self.cache[url]
        self.times[url] = at
        return items


def inputs(series, key, markets, sources):
    sources.times = {}
    fetch = sources.fetch
    now = time.time()
    if series == "KXNBAGAME":
        day = datetime.strptime(key.split("-")[1][:7], "%y%b%d")
        doc = fetch(f"{ESPN}/scoreboard?dates={day:%Y%m%d}")
        game = games(doc["events"], now).get(key)
        if not game:
            return None
        model = basketball(game, fetch)
        return model, lambda m, mid: sports(m, key, model)
    if series in s.BLS:
        doc = fetch("https://api.bls.gov/publicAPI/v2/timeseries/data/" + s.BLS[series])
        model = s.bls(doc, series)
        return model, lambda m, mid: macro(m, key, model)
    if series in COINS:
        url = "https://api.exchange.coinbase.com/products/" + COINS[series][0] + "-USD/"
        candles = fetch(url+"candles?granularity=3600")
        ticker = fetch(url+"ticker")
        at = live.stamp(ticker["time"])
        if not 0 <= time.time()-at <= 120:
            raise ValueError("stale spot")
        model = dict(spot=float(ticker["price"]), issued=at, sigma=s.volatility(candles, now))
        return model, lambda m, mid: coin(m, series, model, now)
    if series == "KXBIGGESTQUAKEMONTH":
        doc = fetch("https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson"
                    "&minmagnitude=6.6&starttime=2017-01-01&eventtype=earthquake")
        issued = doc["metadata"]["generated"]/1000
        if not 0 <= time.time()-issued <= 3600 or len(doc["features"]) != doc["metadata"]["count"]:
            raise ValueError("invalid seismic catalog")
        model = dict(issued=issued, count=len(doc["features"]))
        return model, lambda m, mid: quake(m, doc, now)
    if series == "KXTOPSONG":
        data = fetch("https://itunes.apple.com/us/rss/topsongs/limit=100/json")["feed"]
        issued = live.stamp(data["updated"]["label"])
        if not 0 <= time.time()-issued <= 86400 or not 80 <= len(data["entry"]) <= 100:
            raise ValueError("stale or incomplete chart")
        tracks = [s.title(t["im:name"]["label"]) for t in data["entry"]]
        counts = Counter(tracks)
        names = Counter(s.title(m["yes_sub_title"]) for m in markets)
        ranks = {t:i for i,t in enumerate(tracks,1) if counts[t] == names[t] == 1}
        model = dict(issued=issued, ranks=ranks, entries=len(tracks),
                     normalizer=1+sum(i**-1.2 for i in range(1,len(tracks)+1)))
        return model, lambda m, mid: chart(m, model)
    politics = sources.rss("Politics")
    front = sources.rss("HomePage")
    items = list(set(politics + front))
    share = len(set(front) & set(politics))/len(front)
    model = dict(articles=len(items), latest=max(t for t,_ in items), share=share,
                 pressure={m["yes_sub_title"]: s.pressure(items,m["yes_sub_title"]) for m in markets})
    return model, lambda m, mid: headlines(m, series, model, now, mid)


def events(series, seen):
    data, now = live.get(f"{live.API}/markets?series_ticker={series}&status=open&limit=1000")
    if data.get("cursor"):
        raise ValueError("incomplete market list")
    keys = {}
    for m in data["markets"]:
        key = m["event_ticker"]
        if key in seen or not key.startswith(series+"-") or not eligible(m, now):
            continue
        close = live.stamp(m["close_time"])
        if series in COINS and not (6*3600 <= close-now <= 8*86400):
            continue
        if series in s.BLS and close-now > 40*86400:
            continue
        if series == "KXNBAGAME" and close-now > 5*86400:
            continue
        keys[key] = close
    return sorted(keys, key=keys.get)


def prepare(series, key, sources):
    data, now = live.get(f"{live.API}/events/{key}")
    event = data["event"]
    if event["event_ticker"] != key or event["series_ticker"] != series:
        raise ValueError("event mismatch")
    info = sources.fetch(f"{live.API}/series/{series}")["series"]
    kind = event.get("fee_type_override") or info["fee_type"]
    multiplier = event.get("fee_multiplier_override")
    if multiplier is None:
        multiplier = info["fee_multiplier"]
    # The one-unit execution model currently charges the ordinary 7% quadratic fee.
    if info["ticker"] != series or kind not in ("quadratic", "quadratic_with_maker_fees") or multiplier != 1:
        raise ValueError("unsupported fees")
    markets = [m for m in data["markets"] if m["event_ticker"] == key and eligible(m, now)]
    if not markets:
        return None
    pair = inputs(series, key, markets, sources)
    if not pair:
        return None
    model, estimate = pair
    # Cap correlated bets and network work. Take central, narrow lines first,
    # choosing only one side of an NBA game to avoid complementary observations.
    ranked = sorted(markets, key=lambda m: (
        float(m["yes_ask_dollars"]) - float(m["yes_bid_dollars"]),
        abs(float(m["yes_bid_dollars"]) + float(m["yes_ask_dollars"]) - 1), m["ticker"]))
    quotes = []
    for m in ranked:
        if estimate(m, .5) is None:
            continue
        q = live.depth(m["ticker"])
        if not q:
            continue
        p = estimate(m, (q["bid"]+q["ask"])/2)
        if p is None or not 0 <= p <= 1:
            continue
        quotes.append(dict(q, ticker=m["ticker"], probability=p, volume=m["volume_24h_fp"],
                           rule=m["rules_primary"], close=live.stamp(m["close_time"])))
        if len(quotes) >= (1 if series == "KXNBAGAME" else 12):
            break
    if not quotes:
        return None
    return dict(event=key, category=CATEGORIES[series], model=series.lower()+"-v1",
                sources=sources.times.copy(), inputs=model, multiplier=multiplier, fee_type=kind,
                quotes=quotes, order=live.choose(quotes, time.time()))


def collect(journal, publish, pause_weak=False):
    seen = {r["data"]["event"] for r in journal.rows if r["kind"] == "forecast"}
    last = {r["data"]["series"]: r["recorded"] for r in journal.rows if r["kind"] == "bls_check"}
    sources = Sources()
    for series in CATEGORIES:
        if pause_weak and series in COINS:
            continue
        # The unauthenticated BLS quota is shared. Persist attempted checks so
        # restarts cannot turn an unavailable release into a request storm.
        if series in s.BLS and time.time() - last.get(series, 0) < 21600:
            continue
        try:
            keys = events(series, seen)
        except ERRORS as exc:
            print("discovery unavailable", series, str(exc)[:100], flush=True)
            continue
        if series in s.BLS and keys:
            journal.append("bls_check", dict(series=series))
        for key in keys:
            try:
                d = prepare(series, key, sources)
            except ERRORS as exc:
                print("source unavailable", key, str(exc)[:100], flush=True)
                continue
            if d:
                publish(d)
