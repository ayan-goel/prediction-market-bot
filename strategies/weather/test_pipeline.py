"""Exercise the entire offline join with synthetic quotes and delayed outcomes."""

from datetime import timedelta
from pathlib import Path
from weather.forecasts import START, clock, SITES
from weather.evaluate import read, run, write
from weather.validate import verify


def build_fixture(root: Path):
    series = "KXHIGHNY"
    markets = []
    forecasts = []
    prints = []
    coverage = []
    release = []
    climate = []
    for i in range(92):
        d = START + timedelta(days=i)
        day = str(d)
        t = clock(d, SITES[series])[1]
        for j, (lo, hi) in enumerate(
            [("", 67), (68, 69), (70, 71), (72, 73), (74, 75), (76, "")]
        ):
            ticker = f"{day}-{j}"
            markets.append(
                dict(
                    series=series,
                    day=day,
                    ticker=ticker,
                    low=lo,
                    high=hi,
                    decision=t,
                    settlement=t + 86401,
                    actual=72,
                    yes=int(j == 3),
                    bid=0.13,
                    ask=0.19,
                    next_bid=0.13,
                    next_ask=0.19,
                    rate=0.07,
                )
            )
        forecasts.append(
            dict(
                series=series,
                day=day,
                issued=t - 30000,
                available=t - 18000,
                forecast=70,
            )
        )
        prints.append(
            dict(
                ticker=f"{day}-3", taker_side="yes", yes_price_dollars=0.19, count_fp=5
            )
        )
        coverage.append(dict(series_ticker=series, target_date=day, complete=1))
        climate.append(dict(series=series, day=day, high=72))
        release.extend(
            dict(series=series, day=day, source=m, last_modified=t - 25000, verified=1)
            for m in ("gfs_global", "gfs_hrrr")
        )
    for key, rows in [
        ("markets", markets),
        ("liquidity", prints),
        ("liquidity_coverage", coverage),
        ("release", release),
        ("climate", climate),
    ]:
        write(root / (key + ".tsv"), rows)
    for key, names in [
        ("nws", ["nws_point"]),
        ("grid", ["gfs_global", "gfs_hrrr"]),
        ("mos", ["gfs_mos"]),
        ("blend", ["nbm"]),
    ]:
        write(
            root / (key + ".tsv"), [dict(r, source=n) for r in forecasts for n in names]
        )


def test_offline_study(tmp_path):
    build_fixture(tmp_path)
    run(tmp_path)
    verify(tmp_path)
    trials = read(tmp_path / "trials.tsv")
    assert len(trials) == 84
    assert not any(r["pass"] == "True" for r in trials)
    assert all(r["trades"] == "NA" for r in trials if r["method"] == "depth")
    assert all(
        r["trades"] == "31"
        for r in trials
        if r["period"] == "holdout" and r["method"] == "print"
    )
