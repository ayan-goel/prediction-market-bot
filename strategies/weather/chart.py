"""Render preselected July comparisons, with unavailable evidence left blank."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from weather.evaluate import read
from weather.study import MODELS

LABELS = {
    "gfs_global": "GFS grid",
    "gfs_hrrr": "HRRR grid",
    "gfs_mos": "GFS MOS",
    "nbm": "NOAA blend",
    "nws_point": "NWS point",
    "pool": "Equal weight",
    "blend": "Half market",
}


def chart(root):
    paired = {
        r["model"]: r for r in read(root / "paired.tsv") if r["period"] == "holdout"
    }
    results = {
        (r["model"], r["method"], r["threshold"]): r
        for r in read(root / "trials.tsv")
        if r["period"] == "holdout"
    }
    fig, (forecast, trading) = plt.subplots(
        1, 2, figsize=(12, 5.5), gridspec_kw={"width_ratios": [1, 1.2]}
    )
    fig.subplots_adjust(left=0.14, right=0.96, bottom=0.24, top=0.76, wspace=0.23)
    fig.text(
        0.04,
        0.92,
        "July holdout   /   Daily temperature highs",
        fontsize=17,
        fontweight="bold",
        color="#142536",
    )
    fig.text(
        0.04,
        0.85,
        "Positive score differences favor Kalshi midpoints. The P&L estimates assume five contracts were available.",
        fontsize=10,
        color="#475869",
    )
    for ax in (forecast, trading):
        ax.set_ylim(len(MODELS) - 0.5, -0.5)
        ax.axvline(0, color="#66798A", lw=1)
        ax.set_axisbelow(True)
        ax.grid(axis="x", color="#e4e9ee", linewidth=0.8)
        ax.spines[:].set_visible(False)
        ax.tick_params(axis="both", length=0, pad=6, labelcolor="#36495A")
        ax.set_yticks(range(len(MODELS)))
    forecast.set_yticklabels([LABELS[m] for m in MODELS])
    trading.set_yticklabels([])
    forecast.set_title(
        "Brier difference vs midpoint", loc="left", fontweight="bold", pad=10
    )
    trading.set_title(
        "Indicative P&L after taker fees", loc="left", fontweight="bold", pad=10
    )
    for i, name in enumerate(MODELS):
        r = paired.get(name)
        if r:
            lo, mid, hi = map(float, (r["lower"], r["difference"], r["upper"]))
            color = "#197763" if mid < 0 else "#b34930"
            forecast.hlines(i, lo, hi, color=color, linewidth=2)
            forecast.plot(mid, i, marker="o", markersize=6, color=color)
        for offset, threshold, color in [
            (-0.15, "0.05", "#224D76"),
            (0.15, "0.1", "#d18a2f"),
        ]:
            row = results[(name, "quote", threshold)]
            if int(row["trades"]):
                net = float(row["net"])
                trading.barh(i + offset, net, height=0.25, color=color)
                if abs(net) < 1:
                    trading.annotate(
                        f"{net:+.2f}",
                        (0, i + offset),
                        xytext=(3, 0),
                        textcoords="offset points",
                        va="center",
                        fontsize=8,
                        color="#475869",
                    )
    trading.margins(x=0.1)
    forecast.set_xlabel(
        "Model minus market  ·  95% date bootstrap", fontsize=9, labelpad=13
    )
    trading.set_xlabel(
        "US dollars  ·  five contracts per order", fontsize=9, labelpad=13
    )
    trading.legend(
        handles=[
            plt.Rectangle((0, 0), 1, 1, color=c, label=label)
            for c, label in [
                ("#224D76", "5¢ entry threshold"),
                ("#d18a2f", "10¢ entry threshold"),
            ]
        ],
        loc="lower center",
        bbox_to_anchor=(0.5, -0.42),
        frameon=False,
        ncol=2,
        fontsize=9,
    )
    fig.text(
        0.04,
        0.045,
        "Half market had only six days with complete quotes.",
        fontsize=9,
        color="#475869",
    )
    fig.savefig(root / "holdout.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    chart(**vars(p.parse_args()))
