"""Run the high minus low test on random non-event dates.

Run with  python -m scripts.placebo
Writes data/placebo_hml.csv.
"""
import pandas as pd

from src.config import DATA, EVENTS, N_PLACEBO, SEED, WINDOWS
from src.data import load_returns
from src.eventstudy import event_position, run_event
from src.placebo import draw_placebo_positions
from src.portfolio import exposure_groups, hml_car


def main():
    firm_ret, mkt_ret = load_returns()
    exp = pd.read_csv(DATA / "exposure.csv").set_index("yahoo_ticker").loc[list(firm_ret.columns)]
    high, low = exposure_groups(exp["aiie"].to_numpy())
    R, m = firm_ret.to_numpy(), mkt_ret.to_numpy()
    events = [event_position(mkt_ret.index, e["day0"]) for e in EVENTS]
    positions = draw_placebo_positions(len(mkt_ret), events, N_PLACEBO, SEED)

    rows = []
    for p in positions:
        earlier = [q for q in events if q < p]
        res = run_event(R, m, int(p), earlier)
        row = {"placebo_date": mkt_ret.index[p].date(), "position": int(p)}
        for name in WINDOWS:
            row[f"car_{name}"] = hml_car(res.cars[name], high, low)
        rows.append(row)
    out = pd.DataFrame(rows)
    out.to_csv(DATA / "placebo_hml.csv", index=False, float_format="%.6f")
    print(len(out), "placebo dates from", out["placebo_date"].min(), "to", out["placebo_date"].max())
    print(out[[f"car_{n}" for n in WINDOWS]].describe().round(4).to_string())


if __name__ == "__main__":
    main()
