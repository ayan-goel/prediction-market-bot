import math
from statistics import NormalDist, stdev


def volatility(rows, now):
    end = int(now // 3600) * 3600
    prices = {r[0]: r[4] for r in rows if r[0] < end}
    # Exchange downtime can leave holes. Never treat the whole gap as an
    # hourly return. Use the latest 167 adjacent pairs within two weeks.
    hours = [t for t in sorted(prices, reverse=True) if t-3600 in prices
             and t >= end-335*3600][:167]
    if len(hours) < 167 or hours[0] != end-3600:
        raise ValueError("insufficient recent hourly returns")
    return stdev(math.log(prices[t]/prices[t-3600]) for t in hours)


def crypto(spot, sigma, hours, target):
    # A driftless price diffusion, with Coinbase as a proxy for CF Benchmarks.
    deviation = sigma * math.sqrt(hours)
    return 1 - NormalDist(math.log(spot)-deviation**2/2, deviation).cdf(math.log(target))
