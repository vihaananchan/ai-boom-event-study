"""Figures in the Ledger style. Every figure is built from the CSV files in data/."""
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager
from matplotlib.ticker import FuncFormatter

from src.config import DATA, EVENTS, ROOT
from src.config import FIGURE_COLOURS as C

EVENT_LABEL = {e["id"]: e["label"] for e in EVENTS}
EVENT_DATE = {e["id"]: pd.Timestamp(e["day0"]).strftime("%-d %b %Y") for e in EVENTS}


def setup():
    for f in (ROOT / "paper" / "fonts").glob("Inter-*.ttf"):
        font_manager.fontManager.addfont(str(f))
    plt.style.use(ROOT / "ledger.mplstyle")


def pct(sign=True, digits=1):
    fmt = f"{{:+.{digits}f}}%" if sign else f"{{:.{digits}f}}%"
    def show(v, _):
        if abs(v) < 1e-12:
            return "0%"
        return fmt.format(v * 100).replace("-", "−")

    return FuncFormatter(show)


def save(fig, name):
    for ext in ("png", "pdf"):
        fig.savefig(ROOT / "figures" / f"{name}.{ext}")


def sector_chart(window="primary"):
    """Mean CAR by sector for every event, one small panel per event."""
    df = pd.read_csv(DATA / "sector_car.csv")
    df = df[df["window"] == window]
    exp = pd.read_csv(DATA / "exposure.csv").merge(pd.read_csv(DATA / "firms.csv")[["yahoo_ticker", "sector"]])
    order = exp.groupby("sector")["aiie"].mean().sort_values(ascending=False).index.tolist()
    fig, axes = plt.subplots(2, 3, figsize=(7.2, 5.6), sharey=True)
    for ax, e in zip(axes.flat, EVENTS, strict=True):
        d = df[df["event"] == e["id"]].set_index("sector").reindex(order)
        y = np.arange(len(order))
        colours = [C["blue"] if v >= 0 else C["rust"] for v in d["mean_car"]]
        ax.barh(y, d["mean_car"], height=0.62, color=colours)
        ax.errorbar(d["mean_car"], y, xerr=1.96 * d["se"], fmt="none", ecolor=C["ink3"], elinewidth=0.8, capsize=0)
        ax.axvline(0, color=C["ink2"], lw=0.8)
        ax.set_title(EVENT_LABEL[e["id"]], fontsize=8.5, loc="left", pad=15)
        ax.text(0, 1.02, EVENT_DATE[e["id"]], transform=ax.transAxes, fontsize=7.5, color=C["ink3"], va="bottom")
        ax.xaxis.set_major_formatter(pct(digits=0))
        ax.grid(axis="y", visible=False)
        ax.tick_params(axis="x", labelsize=7.5)
    axes[0, 0].set_yticks(np.arange(len(order)), order)
    axes[0, 0].invert_yaxis()
    for ax in axes[1:, 0]:
        ax.set_yticks(np.arange(len(order)), order)
    fig.supxlabel("Mean CAR from day 0 to +3, with 95% intervals. Sectors run from highest to lowest mean AI exposure.",
                  fontsize=7.5, color=C["ink2"], x=0.5, y=-0.01)
    fig.tight_layout(h_pad=2.2, w_pad=0.8)
    return fig


def coefficient_chart(window="primary"):
    """Slope of CAR on standardised AIIE for each event and specification."""
    reg = pd.read_csv(DATA / "regression_results.csv")
    reg = reg[reg["window"] == window]
    labels = {"A": "No controls", "B": "Sector dummies", "C": "Sector dummies and AI supplier flag"}
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    ids = [e["id"] for e in EVENTS]
    colours = [C["blue"], C["gold"], C["teal"]]
    for k, spec in enumerate(labels):
        d = reg[reg["spec"] == spec].set_index("event").reindex(ids)
        y = np.arange(len(ids)) + (k - 1) * 0.22
        ax.errorbar(d["coef"], y, xerr=1.96 * d["se"], fmt="o", color=colours[k], ms=4.5, elinewidth=1.6,
                    capsize=0, label=labels[spec])
    ax.axvline(0, color=C["ink2"], lw=0.8)
    ax.set_yticks(np.arange(len(ids)), [EVENT_LABEL[i] for i in ids])
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(pct(digits=0))
    ax.set_xlabel("Change in CAR from day 0 to +3 for one standard deviation more AI exposure (95% intervals)")
    ax.legend(loc="lower right")
    fig.tight_layout()
    return fig


mpl.rcParams["axes.unicode_minus"] = True
