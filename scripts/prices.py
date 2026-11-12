"""Download daily adjusted prices for the sample and the S&P 500 index.

Prices go to data/raw/prices (ignored by git, Yahoo data is for personal use).
Only the coverage log is committed.
Run with  python -m scripts.prices
"""
import time

import pandas as pd
import yfinance as yf
from yfinance.exceptions import YFException

from src.config import DATA, MARKET_TICKER, PRICE_END, PRICE_START, RAW

PRICES = RAW / "prices"
PAUSE = 0.7


def cache_path(ticker):
    return PRICES / (ticker.replace("^", "_") + ".csv")


def fetch(ticker):
    path = cache_path(ticker)
    if path.exists():
        return pd.read_csv(path, index_col=0, parse_dates=True)["Close"]
    for attempt in range(4):
        try:
            hist = yf.Ticker(ticker).history(start=PRICE_START, end=PRICE_END, auto_adjust=True)
            break
        except (YFException, OSError):
            time.sleep(5 * (attempt + 1))
            hist = pd.DataFrame()
    time.sleep(PAUSE)
    if hist.empty:
        return pd.Series(dtype=float, name="Close")
    close = hist["Close"].copy()
    close.index = pd.to_datetime(close.index.date)
    PRICES.mkdir(parents=True, exist_ok=True)
    close.to_frame("Close").to_csv(path)
    return close


def load_prices(tickers):
    """Wide frame of adjusted closes, one column per ticker, for the cached files."""
    cols = {t: pd.read_csv(cache_path(t), index_col=0, parse_dates=True)["Close"] for t in tickers}
    return pd.DataFrame(cols).sort_index()


def main():
    firms = pd.read_csv(DATA / "firms.csv", dtype={"sic": str})
    market = fetch(MARKET_TICKER)
    print("index", len(market), market.index.min().date(), market.index.max().date())
    rows = []
    for t in firms["yahoo_ticker"]:
        s = fetch(t).dropna()
        if s.empty:
            rows.append({"yahoo_ticker": t, "first_date": "", "last_date": "", "n_days": 0,
                         "missing_days": "", "status": "no data"})
            continue
        span = market.loc[s.index.min():s.index.max()].index
        missing = len(span.difference(s.index))
        ok = s.index.min() <= pd.Timestamp("2022-05-20") and s.index.max() >= pd.Timestamp("2026-09-11")
        rows.append({"yahoo_ticker": t, "first_date": s.index.min().date(), "last_date": s.index.max().date(),
                     "n_days": len(s), "missing_days": missing,
                     "status": "ok" if ok else "history too short"})
    cov = pd.DataFrame(rows)
    cov.to_csv(DATA / "price_coverage.csv", index=False)
    print(cov["status"].value_counts().to_string())
    print(cov[cov["status"] != "ok"].to_string())


if __name__ == "__main__":
    main()
