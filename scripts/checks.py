"""Repeat the high minus low test on reduced samples.

Run with  python -m scripts.checks
Writes data/hml_checks.csv. Terciles are cut again inside each reduced sample.
"""
import pandas as pd

from src.config import DATA, EVENTS, WINDOWS
from src.data import load_returns
from src.eventstudy import event_position, run_event
from src.portfolio import exposure_groups, portfolio_test

CHECK_WINDOWS = ["primary", "wide"]


def main():
    firm_ret, mkt_ret = load_returns()
    exp = pd.read_csv(DATA / "exposure.csv").set_index("yahoo_ticker").loc[list(firm_ret.columns)]
    sec = pd.read_csv(DATA / "firms.csv").set_index("yahoo_ticker")["sector"].loc[exp.index]
    samples = {
        "all firms": pd.Series(True, index=exp.index),
        "without financials": sec != "Financials",
        "without Nvidia": exp.index != "NVDA",
        "without AI suppliers": exp["ai_supplier"] == 0,
    }
    R, m = firm_ret.to_numpy(), mkt_ret.to_numpy()
    positions = {e["id"]: event_position(mkt_ret.index, e["day0"]) for e in EVENTS}
    rows = []
    for e in EVENTS:
        p = positions[e["id"]]
        res = run_event(R, m, p, [q for q in positions.values() if q < p], firm_ret.columns)
        for label, keep in samples.items():
            keep = pd.Series(keep, index=exp.index).to_numpy()
            high, low = exposure_groups(exp["aiie"].where(keep).to_numpy())
            high, low = high & keep, low & keep
            for name in CHECK_WINDOWS:
                a, b = WINDOWS[name]
                stat = portfolio_test(res.resid, res.cars[name], b - a + 1, high, low)
                rows.append({"event": e["id"], "window": name, "sample": label, "n_firms": int(keep.sum()), **stat})
    out = pd.DataFrame(rows)
    out.to_csv(DATA / "hml_checks.csv", index=False, float_format="%.6f")
    show = out[out["window"] == "primary"].pivot(index="event", columns="sample", values="car_diff")
    print(show.reindex([e["id"] for e in EVENTS]).round(4).to_string())
    show = out[out["window"] == "primary"].pivot(index="event", columns="sample", values="p_diff")
    print(show.reindex([e["id"] for e in EVENTS]).round(4).to_string())


if __name__ == "__main__":
    main()
