"""Load cached prices and turn them into simple daily returns."""
import pandas as pd

from src.config import DATA, MARKET_TICKER, RAW


def price_path(ticker):
    return RAW / "prices" / (ticker.replace("^", "_") + ".csv")


def load_returns():
    """Return (firm returns, market returns) on the index trading calendar.

    Firms that failed the price coverage check are left out. A gap in a firm's
    prices gives missing returns, never a return stretched over several days.
    """
    cov = pd.read_csv(DATA / "price_coverage.csv")
    tickers = cov.loc[cov["status"] == "ok", "yahoo_ticker"].tolist()
    market = pd.read_csv(price_path(MARKET_TICKER), index_col=0, parse_dates=True)["Close"]
    prices = pd.DataFrame(
        {t: pd.read_csv(price_path(t), index_col=0, parse_dates=True)["Close"] for t in tickers}
    ).reindex(market.index)
    firm_ret = prices.pct_change(fill_method=None)
    firm_ret = firm_ret.iloc[1:]
    mkt_ret = market.pct_change().iloc[1:]
    return firm_ret, mkt_ret
