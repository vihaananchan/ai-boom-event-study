"""Lookups from SIC and NAICS codes to the Language Modeling AIIE score."""
import re

import pandas as pd

from src.config import RAW


def load_aiie():
    a = pd.read_excel(RAW / "aiie_language_modeling.xlsx", sheet_name="LM AIIE", dtype={"NAICS": str})
    a = a.rename(columns={"NAICS Description": "desc", "Language Modeling AIIE": "aiie"})
    a["code"] = a["NAICS"].str[:4]
    covers = []
    for _, r in a.iterrows():
        listed = re.findall(r"\b(\d{4})\b", r["desc"])
        if listed:
            covers.append(set(listed))
        elif r["code"].endswith("0"):
            covers.append({"prefix3:" + r["code"][:3]})
        else:
            covers.append({r["code"]})
    a["covers"] = covers
    return a


def load_concordance():
    c = pd.read_excel(RAW / "sic_to_naics_2002.xls", dtype=str, engine="xlrd")
    c.columns = ["sic", "sic_title", "naics", "naics_title"]
    c = c.dropna(subset=["sic", "naics"])
    c["sic"] = c["sic"].str.strip().str.zfill(4)
    c["n4"] = c["naics"].str.strip().str[:4]
    return c[["sic", "n4"]].drop_duplicates()


def sic_candidates(sic, conc):
    """NAICS 4 digit codes for a SIC code, falling back to the 3 and 2 digit SIC group."""
    for width in (4, 3, 2):
        hit = conc[conc["sic"].str[:width] == sic[:width]]
        if len(hit):
            return sorted(hit["n4"].unique()), f"sic{width}"
    return [], "none"


def aiie_for_n4(n4, aiie):
    """Return (score, rule) for one NAICS 4 digit code."""
    exact = aiie[aiie["covers"].apply(lambda s: n4 in s or ("prefix3:" + n4[:3]) in s)]
    if len(exact):
        return float(exact["aiie"].mean()), "exact"
    near = aiie[aiie["code"].str[:3] == n4[:3]]
    if len(near):
        return float(near["aiie"].mean()), "naics3"
    near = aiie[aiie["code"].str[:2] == n4[:2]]
    if len(near):
        return float(near["aiie"].mean()), "naics2"
    return float("nan"), "none"
