"""Repeat the main tests with the language model rating as the exposure measure.

Run with  python -m scripts.llm_tests
Writes data/llm_hml.csv, data/llm_regression.csv and data/llm_agreement.csv.
"""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats

from src.config import DATA, EVENTS, WINDOWS
from src.data import load_returns
from src.eventstudy import event_position, run_event
from src.portfolio import portfolio_test

MIN_GROUP = 20
TEST_WINDOWS = ["primary", "wide"]


def main():
    firm_ret, mkt_ret = load_returns()
    tick = list(firm_ret.columns)
    exp = pd.read_csv(DATA / "exposure.csv").set_index("yahoo_ticker").loc[tick]
    sec = pd.read_csv(DATA / "firms.csv").set_index("yahoo_ticker")["sector"].loc[tick]
    llm = pd.read_csv(DATA / "llm_rating.csv").set_index("yahoo_ticker")["llm_median"].reindex(tick)
    rated = llm.notna().to_numpy()
    high = (llm >= 4).to_numpy() & rated
    low = (llm <= 2).to_numpy() & rated
    print("rated", int(rated.sum()), "high", int(high.sum()), "low", int(low.sum()))

    both = pd.DataFrame({"aiie": exp["aiie"], "llm": llm}).dropna()
    rho = stats.spearmanr(both["aiie"], both["llm"])
    agree = pd.DataFrame([{
        "n_rated": int(rated.sum()), "spearman_rho": rho.statistic, "spearman_p": rho.pvalue,
        "n_high": int(high.sum()), "n_low": int(low.sum()),
    }])
    agree.to_csv(DATA / "llm_agreement.csv", index=False, float_format="%.4f")
    both["rank_gap"] = (both["aiie"].rank(pct=True) - both["llm"].rank(pct=True)).abs()
    top = both.sort_values("rank_gap", ascending=False).head(30).reset_index()
    top.merge(exp[["sic_description"]].reset_index(), on="yahoo_ticker").to_csv(
        DATA / "llm_disagreements.csv", index=False, float_format="%.3f")
    print(agree.round(3).to_string(index=False))

    R, m = firm_ret.to_numpy(), mkt_ret.to_numpy()
    positions = {e["id"]: event_position(mkt_ret.index, e["day0"]) for e in EVENTS}
    hml_rows, reg_rows = [], []
    z = (llm - llm.mean()) / llm.std(ddof=0)
    for e in EVENTS:
        p = positions[e["id"]]
        res = run_event(R, m, p, [q for q in positions.values() if q < p], tick)
        for name in TEST_WINDOWS:
            a, b = WINDOWS[name]
            if min(high.sum(), low.sum()) >= MIN_GROUP:
                stat = portfolio_test(res.resid, res.cars[name], b - a + 1, high, low)
                hml_rows.append({"event": e["id"], "window": name, **stat})
            d = pd.DataFrame({"car": res.cars[name], "llm_z": z.to_numpy(), "sector": sec.to_numpy()}).dropna()
            for spec, formula in {"A": "car ~ llm_z", "B": "car ~ llm_z + C(sector)"}.items():
                fit = smf.ols(formula, data=d).fit(cov_type="HC3")
                reg_rows.append({
                    "event": e["id"], "window": name, "spec": spec, "n": int(fit.nobs),
                    "coef": fit.params["llm_z"], "se": fit.bse["llm_z"], "t": fit.tvalues["llm_z"], "p": fit.pvalues["llm_z"],
                })
    if hml_rows:
        pd.DataFrame(hml_rows).to_csv(DATA / "llm_hml.csv", index=False, float_format="%.6f")
    reg = pd.DataFrame(reg_rows)
    reg.to_csv(DATA / "llm_regression.csv", index=False, float_format="%.6f")
    if hml_rows:
        h = pd.DataFrame(hml_rows)
        print(h[h["window"] == "primary"][["event", "n_high", "n_low", "car_diff", "t_diff", "p_diff"]].round(4).to_string(index=False))
    print(reg[(reg["window"] == "primary")].pivot(index="event", columns="spec", values=["coef", "p"]).round(4).to_string())
    assert not np.isnan(reg["coef"]).any()


if __name__ == "__main__":
    main()
