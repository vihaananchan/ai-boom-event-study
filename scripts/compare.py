"""High minus low exposure comparison for every event.

Run  python -m scripts.placebo  first, then  python -m scripts.compare
Writes data/hml_results.csv.
"""
import numpy as np
import pandas as pd

from src.config import DATA, EVENTS, WINDOWS
from src.data import load_returns
from src.eventstudy import event_position, run_event
from src.placebo import placebo_p
from src.portfolio import exposure_groups, portfolio_test

USE_WINDOWS = list(WINDOWS)


def load_exposure(tickers):
    exp = pd.read_csv(DATA / "exposure.csv", dtype={"sic": str}).set_index("yahoo_ticker")
    return exp.loc[list(tickers)]


def main():
    firm_ret, mkt_ret = load_returns()
    exp = load_exposure(firm_ret.columns)
    high, low = exposure_groups(exp["aiie"].to_numpy())
    print("high group", int(high.sum()), "low group", int(low.sum()), "of", len(exp))
    R, m = firm_ret.to_numpy(), mkt_ret.to_numpy()
    positions = {e["id"]: event_position(mkt_ret.index, e["day0"]) for e in EVENTS}

    placebo = pd.read_csv(DATA / "placebo_hml.csv")
    rows = []
    for e in EVENTS:
        p = positions[e["id"]]
        earlier = [q for q in positions.values() if q < p]
        res = run_event(R, m, p, earlier, firm_ret.columns)
        for name in USE_WINDOWS:
            a, b = WINDOWS[name]
            stat = portfolio_test(res.resid, res.cars[name], b - a + 1, high, low)
            stat["placebo_p"] = placebo_p(stat["car_diff"], placebo[f"car_{name}"])
            stat["placebo_sd"] = float(placebo[f"car_{name}"].std())
            rows.append({"event": e["id"], "window": name, **stat})
    out = pd.DataFrame(rows)
    out.to_csv(DATA / "hml_results.csv", index=False, float_format="%.6f")
    show = out[["event", "window", "n_high", "n_low", "car_high", "car_low", "car_diff", "t_diff", "p_diff", "welch_t", "welch_p", "placebo_p"]]
    print(show.round(4).to_string())
    print("any NaN:", bool(np.isnan(out.select_dtypes("number").to_numpy()).any()))


if __name__ == "__main__":
    main()
