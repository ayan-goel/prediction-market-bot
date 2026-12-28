from datetime import date, timedelta
from statistics import NormalDist, mean, stdev

BLS = {"KXCPI": "CUSR0000SA0", "KXPAYROLLS": "CES0000000001"}


def bls(doc, series):
    row, = doc["Results"]["series"]
    if doc["status"] != "REQUEST_SUCCEEDED" or row["seriesID"] != BLS[series]:
        raise ValueError("wrong BLS series")
    months = [x for x in row["data"] if x["period"] != "M13"][:13]
    points = [(date(int(x["year"]), int(x["period"][1:]), 1), float(x["value"]))
              for x in months]
    if len(points) < 10:
        raise ValueError("short BLS history")
    changes = []
    for (day, value), (prior, old) in zip(points, points[1:]):
        if (day - timedelta(days=1)).replace(day=1) != prior or not value > 0 or not old > 0:
            raise ValueError("missing BLS release")
        changes.append(100*(value/old-1) if series == "KXCPI" else 1000*(value-old))
    target = (points[0][0] + timedelta(days=32)).replace(day=1)
    # Blend recent and trailing changes. Floors guard against a run of nearly
    # identical releases creating an implausibly certain forecast.
    return dict(series=series, month=str(target), changes=changes,
                mean=(mean(changes[:3])+mean(changes))/2,
                sigma=max(stdev(changes), .12 if series == "KXCPI" else 75000))


def economic(model, event, cut):
    day = date.fromisoformat(model["month"])
    if event == f"{model['series']}-{day:%y%b}".upper():
        # Strict "above" rules on tenths of a percent or thousands of jobs.
        boundary = cut + (.05 if model["series"] == "KXCPI" else 500)
        return 1 - NormalDist(model["mean"], model["sigma"]).cdf(boundary)
