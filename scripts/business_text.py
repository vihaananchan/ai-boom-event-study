"""Fetch the business description (Item 1) from each firm's last 10-K filed before 30 Nov 2022.

Run with  python -m scripts.business_text
Text goes to data/raw/business (ignored by git). The filing list is saved to
data/business_filings.csv.
"""
import re

import pandas as pd
from bs4 import BeautifulSoup

from src import sec
from src.config import DATA, RAW

CUTOFF = "2022-11-30"
KEEP_CHARS = 5000
OUT = RAW / "business"


def tenk_filings(cik):
    sub = sec.get(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json")
    blocks = [sub["filings"]["recent"]]
    for f in sub["filings"].get("files", []):
        blocks.append(sec.get("https://data.sec.gov/submissions/" + f["name"]))
    rows = []
    for b in blocks:
        for form, date, acc, doc in zip(b["form"], b["filingDate"], b["accessionNumber"], b["primaryDocument"], strict=True):
            if form == "10-K" and date <= CUTOFF:
                rows.append((date, acc, doc))
    return max(rows) if rows else None


def clean(html):
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style"]):
        tag.decompose()
    return re.sub(r"\s+", " ", soup.get_text(" ")).strip()


# Filings that do not use the usual Item 1 heading. Each pattern marks where the business description starts.
ANCHORS = {
    "CLX": r"Clorox Company is a leading multinational manufacturer",
    "PCG": r"PG&E Corporation, incorporated in California in 1995, is a holding company",
    "C": r"Citigroup is a global diversified financial services holding company",
    "CAH": r"Cardinal Health, Inc\. is a global integrated healthcare",
    "EIX": r"Edison International is the ultimate parent holding company of SCE and Edison Energy\. SCE is an",
    "GE": r"General Electric Company \(General Electric, GE or the Company\) is a high-tech",
    "ILMN": r"Business Overview We are a provider of sequencing",
    "INTC": r"We are an industry leader",
    "PHM": r"Business General PulteGroup",
    "SYF": r"We are a premier consumer financial services company",
}


def looks_like_reference(text, m):
    """True when the match sits inside a sentence that points to Item 1, not at a heading."""
    before = text[max(0, m.start() - 20) : m.start()].lower().rstrip()
    after = text[m.end() : m.end() + 3].lstrip()
    if re.search(r"(see|in|under|to|and|of|\u201c|\"|\u2019)$", before):
        return True
    return after[:1] in ("\u2014", "\u2013", "-", "\u201d", '"', ",")


def item_one(text, ticker=""):
    """The text after the Item 1 Business heading. Takes the first heading with a real section after it, which skips the contents page."""
    dash = r"[\.\:\-\u2013\u2014]*"
    pattern = rf"i\s?tems?\s*1\s*{dash}\s*(?:(?:and|&)\s*2\s*{dash})?\s*(?:\|\s*)?[\-\u2013\u2014]?\s*b\s?usiness"
    best = None
    for strict in (True, False):
        for m in re.finditer(pattern, text, flags=re.IGNORECASE):
            if strict and looks_like_reference(text, m):
                continue
            nxt = re.search(r"item\s*1a\s*[\.\:\-\u2013\u2014]*\s*(?:\|\s*)?risk\s*factors", text[m.end():], flags=re.IGNORECASE)
            length = nxt.start() if nxt else min(len(text) - m.end(), 300000)
            if length >= 3000:
                best = m.end()
                break
        if best is not None:
            break
    if ticker in ANCHORS:
        m = re.search(ANCHORS[ticker], text)
        if m:
            return text[m.start() : m.start() + KEEP_CHARS].strip()
    if best is None:
        return None
    body = text[best : best + 20000].strip()
    if "forward-looking" in body[:400].lower():
        m = re.search(r"\b(General|Overview|Our Company|Business Overview)\b", body[600:])
        if m:
            body = body[600 + m.start() :]
    return body.lstrip(". ")[:KEEP_CHARS]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    firms = pd.read_csv(DATA / "firms.csv")
    cov = pd.read_csv(DATA / "price_coverage.csv")
    firms = firms[firms["yahoo_ticker"].isin(cov.loc[cov["status"] == "ok", "yahoo_ticker"])]
    rows = []
    for _, f in firms.iterrows():
        t = f["yahoo_ticker"]
        row = {"yahoo_ticker": t, "filing_date": "", "accession": "", "status": ""}
        hit = tenk_filings(f["cik"])
        if hit is None:
            row["status"] = "no 10-K before cutoff"
        else:
            date, acc, doc = hit
            url = f"https://www.sec.gov/Archives/edgar/data/{int(f['cik'])}/{acc.replace('-', '')}/{doc}"
            row.update(filing_date=date, accession=acc)
            text = item_one(clean(sec.get(url, as_json=False)), t)
            if text is None:
                row["status"] = "Item 1 not found"
            elif len(re.findall(r"\b\d{1,3}\b", text[:600])) > 12:
                row["status"] = "contents page, not a description"
            else:
                (OUT / f"{t}.txt").write_text(text)
                row["status"] = "ok"
        rows.append(row)
    out = pd.DataFrame(rows)
    out.to_csv(DATA / "business_filings.csv", index=False)
    print(out["status"].value_counts().to_string())
    print(out[out["status"] != "ok"].to_string())


if __name__ == "__main__":
    main()
