"""Figures in the Ledger style. Every figure is built from the CSV files in data/."""
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter

from src.config import DATA, EVENTS, FIGURE_COLOURS_DARK, ROOT
from src.config import FIGURE_COLOURS as C

EVENT_LABEL = {e["id"]: e["label"] for e in EVENTS}
EVENT_DATE = {e["id"]: pd.Timestamp(e["day0"]).strftime("%-d %b %Y") for e in EVENTS}


LIGHT = dict(C)
MODE = {"dark": False}


def setup(dark=False):
    """Load the Ledger style. The colour table C is switched in place, so every chart reads the right palette."""
    for f in (ROOT / "paper" / "fonts").glob("Inter-*.ttf"):
        font_manager.fontManager.addfont(str(f))
    styles = [ROOT / "ledger.mplstyle"] + ([ROOT / "ledger-dark.mplstyle"] if dark else [])
    plt.style.use(styles)
    C.clear()
    C.update(FIGURE_COLOURS_DARK if dark else LIGHT)
    for key in ("blue", "gold", "teal", "rust", "violet", "olive"):
        C.setdefault(key, LIGHT[key])
    MODE["dark"] = dark


def pct(sign=True, digits=1):
    fmt = f"{{:+.{digits}f}}%" if sign else f"{{:.{digits}f}}%"
    def show(v, _):
        if abs(v) < 1e-12:
            return "0%"
        return fmt.format(v * 100).replace("-", "−")

    return FuncFormatter(show)


def save(fig, name):
    """Light figures go to png and pdf. Dark ones are png only, for the web page."""
    if MODE["dark"]:
        fig.savefig(ROOT / "figures" / f"{name}_dark.png")
        return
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


def hml_chart(window="primary"):
    """High minus low CAR for each event, against the spread of placebo dates."""
    hml = pd.read_csv(DATA / "hml_results.csv")
    hml = hml[hml["window"] == window].set_index("event").reindex([e["id"] for e in EVENTS])
    placebo = pd.read_csv(DATA / "placebo_hml.csv")[f"car_{window}"]
    lo, hi = placebo.quantile([0.025, 0.975])
    fig, ax = plt.subplots(figsize=(6.4, 3.3))
    x = np.arange(len(hml))
    ax.axhspan(lo, hi, color=C["mid"], zorder=0, lw=0)
    ax.legend(handles=[Patch(facecolor=C["mid"], label="Range holding 95% of 500 placebo dates")], loc="lower left")
    colours = [C["blue"] if v >= 0 else C["rust"] for v in hml["car_diff"]]
    ax.bar(x, hml["car_diff"], width=0.5, color=colours, zorder=2)
    ax.errorbar(x, hml["car_diff"], yerr=1.96 * hml["se_diff"], fmt="none", ecolor=C["ink"], elinewidth=0.9, capsize=2.5, zorder=3)
    for xi, v, se in zip(x, hml["car_diff"], hml["se_diff"], strict=True):
        up = v >= 0
        edge = v + (1.96 * se + 0.003) * (1 if up else -1)
        ax.text(xi, edge, f"{v * 100:+.1f}%".replace("-", "\u2212"), ha="center", va="bottom" if up else "top",
                fontsize=8, color=C["ink"])
    ax.set_ylim(-0.098, 0.05)
    ax.axhline(0, color=C["ink2"], lw=0.8, zorder=3)
    ax.set_xticks(x, [EVENT_LABEL[i].replace(" ", "\n", 1) for i in hml.index], fontsize=8)
    ax.grid(axis="x", visible=False)
    ax.yaxis.set_major_formatter(pct(digits=0))
    ax.set_ylabel("High minus low CAR, day 0 to +3")
    fig.tight_layout()
    return fig


def placebo_chart(window="primary"):
    """Spread of the high minus low CAR on random dates, with the six events marked."""
    hml = pd.read_csv(DATA / "hml_results.csv")
    hml = hml[hml["window"] == window].set_index("event").reindex([e["id"] for e in EVENTS])
    placebo = pd.read_csv(DATA / "placebo_hml.csv")[f"car_{window}"]
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    ax.hist(placebo, bins=36, color=C["blue"], alpha=0.35, zorder=2)
    top = ax.get_ylim()[1]
    ranked = hml["car_diff"].sort_values()
    for k, (ev, v) in enumerate(ranked.items()):
        colour = C["blue"] if v >= 0 else C["rust"]
        height = top * (1.12 + 0.14 * (k % 3))
        ax.plot([v, v], [0, height], color=colour, lw=2, zorder=3)
        side = {0: "center", 1: "right", 2: "left", 3: "right", 4: "left", 5: "center"}[k]
        pad = 0.0 if side == "center" else (-0.06 if side == "right" else 0.06)
        ax.text(v + pad * 0.01, height + top * 0.03, EVENT_LABEL[ev].split(" ")[0].replace("-R1", ""), ha=side, va="bottom", fontsize=7.5, color=C["ink"])
    ax.set_ylim(0, top * 1.62)
    ax.set_yticks([0, 20, 40, 60])
    ax.grid(axis="x", visible=False)
    ax.xaxis.set_major_formatter(pct(digits=0))
    ax.set_xlabel("High minus low CAR, day 0 to +3")
    ax.set_ylabel("Placebo dates")
    fig.tight_layout()
    return fig


def path_chart(groups):
    """Average cumulative abnormal return from day -1 to +5 for the high and low exposure groups."""
    car = pd.read_csv(DATA / "car_firms.csv")
    days = list(range(-1, 6))
    cols = [f"ar_{d:+d}" for d in days]
    fig, axes = plt.subplots(2, 3, figsize=(7.2, 4.4), sharex=True)
    for ax, e in zip(axes.flat, EVENTS, strict=True):
        d = car[car["event"] == e["id"]].dropna(subset=cols).set_index("yahoo_ticker")
        for label, colour in (("High exposure", C["blue"]), ("Low exposure", C["gold"])):
            members = groups[label].intersection(d.index)
            ax.plot(days, d.loc[members, cols].mean().cumsum().to_numpy(), color=colour, label=label)
        ax.axhline(0, color=C["ink2"], lw=0.8)
        ax.axvline(0, color=C["mid"], lw=1.0)
        ax.set_title(EVENT_LABEL[e["id"]], fontsize=8.5, loc="left")
        ax.yaxis.set_major_formatter(pct(digits=1))
        ax.set_xticks(days)
        ax.grid(axis="x", visible=False)
    for ax in axes[1]:
        ax.set_xlabel("Trading days from day 0")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncols=2, bbox_to_anchor=(0.5, -0.04))
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    return fig


def llm_chart():
    """Language model rating against the AIIE score."""
    exp = pd.read_csv(DATA / "exposure.csv")
    llm = pd.read_csv(DATA / "llm_rating.csv")
    d = exp.merge(llm, on="yahoo_ticker")
    rng = np.random.default_rng(1)
    jitter = rng.uniform(-0.14, 0.14, len(d))
    fig, ax = plt.subplots(figsize=(6.4, 3.2))
    for flag, label, colour in ((0, "Other firms", C["blue"]), (1, "AI suppliers", C["gold"])):
        m = d["ai_supplier"] == flag
        ax.scatter(d.loc[m, "llm_median"] + jitter[m], d.loc[m, "aiie"], s=16, color=colour, alpha=0.85, label=label, lw=0)
    ax.set_xticks([1, 2, 3, 4, 5])
    ax.set_xlabel("Language model rating (median of three runs)")
    ax.set_ylabel("AIIE score")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="lower right")
    fig.tight_layout()
    return fig


def group_members():
    """Tickers in the high and low exposure groups, for the path chart."""
    from src.portfolio import exposure_groups

    exp = pd.read_csv(DATA / "exposure.csv").set_index("yahoo_ticker")
    car = pd.read_csv(DATA / "car_firms.csv")
    tick = exp.loc[car[car["event"] == EVENTS[0]["id"]]["yahoo_ticker"]]
    high, low = exposure_groups(tick["aiie"].to_numpy())
    return {"High exposure": pd.Index(tick.index[high]), "Low exposure": pd.Index(tick.index[low])}


def make_all(dark=False):
    """Draw and save every figure in one colour mode."""
    setup(dark)
    figures = {
        "hml_primary": hml_chart,
        "placebo": placebo_chart,
        "paths": lambda: path_chart(group_members()),
        "sector_car": sector_chart,
        "coefficients": coefficient_chart,
        "llm_vs_aiie": llm_chart,
    }
    for name, draw in figures.items():
        fig = draw()
        save(fig, name)
        plt.close(fig)
    setup(False)
