"""Estimate the market model for every firm and event and save abnormal returns and CARs.

Run with  python -m scripts.abnormal
Writes data/car_firms.csv (one row per firm and event) and data/event_sample.csv.
"""
import numpy as np
import pandas as pd

from src.config import DATA, EVENTS
from src.data import load_returns
from src.eventstudy import event_position, run_event


def main():
    firm_ret, mkt_ret = load_returns()
    index = mkt_ret.index
    R = firm_ret.to_numpy()
    m = mkt_ret.to_numpy()
    positions = {e["id"]: event_position(index, e["day0"]) for e in EVENTS}

    rows, counts = [], []
    for e in EVENTS:
        p = positions[e["id"]]
        earlier = [q for q in positions.values() if q < p]
        res = run_event(R, m, p, earlier, firm_ret.columns)
        df = pd.DataFrame({
            "event": e["id"], "yahoo_ticker": res.tickers,
            "alpha": res.alpha, "beta": res.beta, "sigma": res.sd, "n_est": res.n_est,
        })
        for k, d in enumerate(res.days):
            df[f"ar_{d:+d}"] = res.ar[k]
        for name, car in res.cars.items():
            df[f"car_{name}"] = car
        rows.append(df)
        counts.append({
            "event": e["id"], "day0": e["day0"], "firms_in_sample": len(df),
            "enough_estimation_days": int((res.n_est >= 100).sum()),
            "valid_primary_car": int(df["car_primary"].notna().sum()),
            "valid_wide_car": int(df["car_wide"].notna().sum()),
            "estimation_days_kept": len(res.est_pos),
            "market_car_primary": float(np.nansum(m[p : p + 4])),
        })
    out = pd.concat(rows, ignore_index=True)
    out.to_csv(DATA / "car_firms.csv", index=False, float_format="%.6f")
    pd.DataFrame(counts).to_csv(DATA / "event_sample.csv", index=False, float_format="%.6f")
    print(pd.DataFrame(counts).to_string())


if __name__ == "__main__":
    main()
