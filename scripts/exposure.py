"""Map each firm to a Language Modeling AIIE score through SIC and NAICS.

Run with  python -m scripts.exposure
Needs data/raw/aiie_language_modeling.xlsx (Felten, Raj and Seamans) and the
Census SIC to NAICS file, data/raw/sic_to_naics_2002.xls.
"""
import math

import pandas as pd

from src.aiie import aiie_for_n4, load_aiie, load_concordance, sic_candidates
from src.config import DATA

MAX_SPREAD = 0.8
MAX_CODES = 6


def main():
    aiie = load_aiie()
    conc = load_concordance()
    firms = pd.read_csv(DATA / "firms.csv", dtype={"sic": str})
    overrides = pd.read_csv(DATA / "exposure_overrides.csv", dtype=str).set_index("yahoo_ticker")
    suppliers = pd.read_csv(DATA / "ai_suppliers.csv")

    rows, need_hand = [], []
    for _, f in firms.iterrows():
        sic = f["sic"].zfill(4)
        t = f["yahoo_ticker"]
        if t in overrides.index:
            codes = overrides.loc[t, "naics4"].split()
            method, note = "hand", overrides.loc[t, "note"]
        else:
            codes, method = sic_candidates(sic, conc)
            note = ""
        scored = [(c,) + aiie_for_n4(c, aiie) for c in codes]
        scores = [s for _, s, _ in scored if not math.isnan(s)]
        if method != "hand" and (not scores or max(scores) - min(scores) > MAX_SPREAD or len(codes) > MAX_CODES):
            need_hand.append(t)
            continue
        rows.append({
            "yahoo_ticker": t, "sic": sic, "sic_description": f["sic_description"], "method": method,
            "n_naics": len(codes), "naics4_used": " ".join(codes),
            "naics_rules": " ".join(r for _, _, r in scored),
            "aiie": sum(scores) / len(scores), "note": note,
        })
    if need_hand:
        raise SystemExit("these firms need a hand decision in data/exposure_overrides.csv: " + " ".join(need_hand))

    out = pd.DataFrame(rows)
    out = out.merge(suppliers[["yahoo_ticker", "ai_supplier"]], on="yahoo_ticker", how="left")
    out["ai_supplier"] = out["ai_supplier"].fillna(0).astype(int)
    out["aiie_z"] = (out["aiie"] - out["aiie"].mean()) / out["aiie"].std(ddof=0)
    out.round({"aiie": 4, "aiie_z": 4}).to_csv(DATA / "exposure.csv", index=False)

    log = out[(out["method"] != "sic4") | (out["n_naics"] > 1)]
    log.round({"aiie": 4}).drop(columns=["aiie_z", "ai_supplier"]).to_csv(DATA / "exposure_decisions.csv", index=False)
    print(len(out), "firms scored,", int((out["method"] == "hand").sum()), "by hand,", len(log), "in the decision log")
    print(out["aiie"].describe().round(2).to_string())


if __name__ == "__main__":
    main()
