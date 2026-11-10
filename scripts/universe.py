"""Build the firm list from S&P 500 members on 1 Nov 2022.

Run from the repo root with  python -m scripts.universe
"""
import numpy as np
import pandas as pd
import requests

from src import sec
from src.config import DATA, RAW, SAMPLE_SIZE, SEED, UNIVERSE_DATE

BASE = "https://raw.githubusercontent.com/fja05680/sp500/master/"
HISTORY = "S&P 500 Historical Components & Changes (Updated).csv"
CURRENT = "sp500.csv"

# Tickers that changed since 2022. Checked against the SEC company names.
RENAMES = {
    "ABC": "COR", "FLT": "CPAY", "PKI": "RVTY", "MMC": "MRSH",
    "RE": "EG", "BK": "BNY", "FBHS": "FBIN", "NLOK": "GEN",
}
# The old ticker now belongs to an unrelated company.
REUSED = {"PARA": "ticker now belongs to a different company"}


def download(name):
    path = RAW / name
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        r = requests.get(BASE + requests.utils.quote(name), timeout=60)
        r.raise_for_status()
        path.write_bytes(r.content)
    return path


def members():
    hist = pd.read_csv(download(HISTORY))
    row = hist[hist["date"] == UNIVERSE_DATE]
    if row.empty:
        raise SystemExit("no snapshot for " + UNIVERSE_DATE)
    return sorted(row.iloc[0]["tickers"].split(","))


def stratified(df, n, seed):
    """Proportional allocation by sector (largest remainder), random order inside each sector."""
    rng = np.random.default_rng(seed)
    counts = df["sector"].value_counts().sort_index()
    exact = counts / counts.sum() * n
    take = np.floor(exact).astype(int)
    left = n - take.sum()
    for sector in (exact - take).sort_values(ascending=False).index[:left]:
        take[sector] += 1
    df = df.copy()
    df["draw_rank"] = 0
    for sector, grp in df.groupby("sector"):
        order = rng.permutation(len(grp))
        df.loc[grp.index[order], "draw_rank"] = np.arange(1, len(grp) + 1)
    df["in_sample"] = df.apply(lambda r: r["draw_rank"] <= take[r["sector"]], axis=1)
    return df


def main():
    cur = pd.read_csv(download(CURRENT)).set_index("Symbol")
    hand = pd.read_csv(DATA / "sector_decisions.csv").set_index("yahoo_ticker")
    tickers_json = sec.get("https://www.sec.gov/files/company_tickers.json")
    by_ticker = {v["ticker"]: v for v in tickers_json.values()}

    rows = []
    for t in members():
        row = {"ticker_2022": t, "status": "ok", "reason": ""}
        now = RENAMES.get(t, t)
        entry = by_ticker.get(now) or by_ticker.get(now.replace(".", "-"))
        if t in REUSED:
            row.update(status="excluded", reason=REUSED[t])
        elif entry is None:
            row.update(status="excluded", reason="not in the SEC ticker list, so acquired, merged or delisted")
        else:
            row.update(yahoo_ticker=now.replace(".", "-"), cik=int(entry["cik_str"]), name=entry["title"])
            if now in cur.index:
                row.update(sector=cur.loc[now, "GICS Sector"], sector_source="sp500.csv")
            elif now in hand.index:
                row.update(sector=hand.loc[now, "sector"], sector_source="hand")
            else:
                row.update(status="excluded", reason="no sector found")
        rows.append(row)
    df = pd.DataFrame(rows)

    ok = df["status"] == "ok"
    sic = []
    for cik in df.loc[ok, "cik"]:
        j = sec.get(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json")
        sic.append((j.get("sic"), j.get("sicDescription")))
    df.loc[ok, "sic"] = [s[0] for s in sic]
    df.loc[ok, "sic_description"] = [s[1] for s in sic]
    bad = ok & (df["sic"].isna() | (df["sic"] == ""))
    df.loc[bad, ["status", "reason"]] = ["excluded", "no SIC code at the SEC"]

    df["cik"] = df["cik"].astype("Int64")
    pool = df[df["status"] == "ok"].copy()
    pool = stratified(pool, SAMPLE_SIZE, SEED)
    df = df.merge(pool[["ticker_2022", "draw_rank", "in_sample"]], on="ticker_2022", how="left")
    df["in_sample"] = df["in_sample"].fillna(False).astype(bool)

    cols = ["ticker_2022", "yahoo_ticker", "cik", "name", "sic", "sic_description",
            "sector", "sector_source", "draw_rank", "in_sample"]
    df["draw_rank"] = df["draw_rank"].astype("Int64")
    df[df["status"] == "ok"][cols].to_csv(DATA / "firms_pool.csv", index=False)
    df[df["in_sample"]][cols].to_csv(DATA / "firms.csv", index=False)
    df[["ticker_2022", "status", "reason", "in_sample"]].to_csv(DATA / "universe_log.csv", index=False)
    print(len(df), "members,", int((df["status"] == "ok").sum()), "in the pool,", int(df["in_sample"].sum()), "in the sample")
    print(df[df["in_sample"]]["sector"].value_counts().to_string())


if __name__ == "__main__":
    main()
