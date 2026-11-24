"""Cross-section regressions of CAR on AI exposure, and mean CAR by sector.

Run with  python -m scripts.regress
Writes data/regression_results.csv and data/sector_car.csv.
"""
import pandas as pd
import statsmodels.formula.api as smf

from src.config import DATA, EVENTS, WINDOWS

SPECS = {
    "A": "car ~ aiie_z",
    "B": "car ~ aiie_z + C(sector)",
    "C": "car ~ aiie_z + C(sector) + ai_supplier",
    "D": "car ~ aiie_z + C(sector) + ai_supplier",  # same as C without Nvidia
}


def load():
    car = pd.read_csv(DATA / "car_firms.csv")
    exp = pd.read_csv(DATA / "exposure.csv")[["yahoo_ticker", "aiie", "ai_supplier"]]
    sec = pd.read_csv(DATA / "firms.csv")[["yahoo_ticker", "sector"]]
    df = car.merge(exp, on="yahoo_ticker").merge(sec, on="yahoo_ticker")
    first = df[df["event"] == EVENTS[0]["id"]]
    mean, sd = first["aiie"].mean(), first["aiie"].std(ddof=0)
    df["aiie_z"] = (df["aiie"] - mean) / sd
    return df


def main():
    df = load()
    rows, sectors = [], []
    for e in EVENTS:
        for name in WINDOWS:
            d = df[df["event"] == e["id"]].dropna(subset=[f"car_{name}"]).rename(columns={f"car_{name}": "car"})
            for spec, formula in SPECS.items():
                sub = d[d["yahoo_ticker"] != "NVDA"] if spec == "D" else d
                fit = smf.ols(formula, data=sub).fit(cov_type="HC3")
                row = {
                    "event": e["id"], "window": name, "spec": spec, "n": int(fit.nobs),
                    "coef": fit.params["aiie_z"], "se": fit.bse["aiie_z"],
                    "t": fit.tvalues["aiie_z"], "p": fit.pvalues["aiie_z"], "r2": fit.rsquared,
                }
                if spec in ("C", "D"):
                    row.update(supplier_coef=fit.params["ai_supplier"], supplier_p=fit.pvalues["ai_supplier"])
                rows.append(row)
            g = d.groupby("sector")["car"]
            tab = pd.DataFrame({"n": g.size(), "mean_car": g.mean(), "median_car": g.median(), "sd": g.std()})
            tab["se"] = tab["sd"] / tab["n"] ** 0.5
            tab = tab.reset_index().assign(event=e["id"], window=name)
            sectors.append(tab)
    reg = pd.DataFrame(rows)
    reg.to_csv(DATA / "regression_results.csv", index=False, float_format="%.6f")
    pd.concat(sectors).to_csv(DATA / "sector_car.csv", index=False, float_format="%.6f")
    show = reg[reg["window"] == "primary"].pivot(index="event", columns="spec", values=["coef", "p"])
    print(show.reindex([e["id"] for e in EVENTS]).round(4).to_string())


if __name__ == "__main__":
    main()
