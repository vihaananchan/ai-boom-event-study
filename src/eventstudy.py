"""Market model, abnormal returns and cumulative abnormal returns.

Everything works on trading day positions in the S&P 500 index calendar, so
"day 0" and "+3" always mean trading days.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.config import EST_END, EST_START, MASK_WINDOW, MIN_EST_OBS, WINDOWS


def event_position(index, day0):
    """Position of day 0 in the trading calendar. It must be a trading day."""
    day0 = pd.Timestamp(day0)
    if day0 not in index:
        raise ValueError(f"{day0.date()} is not a trading day in the calendar")
    return int(index.get_loc(day0))


def estimation_positions(p, earlier=(), est=(EST_START, EST_END), mask=MASK_WINDOW):
    """Trading day positions in the estimation window, minus days inside earlier event windows."""
    pos = np.arange(p + est[0], p + est[1] + 1)
    bad = np.zeros(len(pos), dtype=bool)
    for q in earlier:
        bad |= (pos >= q + mask[0]) & (pos <= q + mask[1])
    return pos[~bad]


def fit_market_model(r, m):
    """OLS of each column of r on m, ignoring missing values.

    r is (T, N) and m is (T,). Returns alpha, beta, residual sd (n - 2 degrees
    of freedom), the number of days used, and the residual matrix.
    """
    valid = ~np.isnan(r) & ~np.isnan(m)[:, None]
    n = valid.sum(axis=0)
    mm = np.where(valid, m[:, None], 0.0)
    rr = np.where(valid, r, 0.0)
    with np.errstate(invalid="ignore", divide="ignore"):
        mean_m = mm.sum(axis=0) / n
        mean_r = rr.sum(axis=0) / n
        dm = np.where(valid, m[:, None] - mean_m, 0.0)
        dr = np.where(valid, r - mean_r, 0.0)
        beta = (dm * dr).sum(axis=0) / (dm**2).sum(axis=0)
        alpha = mean_r - beta * mean_m
        resid = np.where(valid, r - alpha - beta * m[:, None], np.nan)
        sd = np.sqrt(np.nansum(resid**2, axis=0) / (n - 2))
    return alpha, beta, sd, n, resid


def car_from(ar, start, end, lo):
    """Sum abnormal returns from day start to day end. ar rows begin at day lo.

    Returns NaN when any day in the window is missing.
    """
    block = ar[start - lo : end - lo + 1]
    return np.where(np.isnan(block).any(axis=0), np.nan, block.sum(axis=0))


@dataclass
class EventResult:
    tickers: list
    p: int
    est_pos: np.ndarray
    alpha: np.ndarray
    beta: np.ndarray
    sd: np.ndarray
    n_est: np.ndarray
    resid: np.ndarray
    ar: np.ndarray
    days: list
    cars: dict


def run_event(R, m, p, earlier=(), tickers=None):
    """Fit the market model for one day 0 position p and return abnormal returns and CARs.

    R is the (T, N) array of firm returns and m the (T,) market return, both on
    the same trading calendar.
    """
    lo = min(w[0] for w in WINDOWS.values())
    hi = max(w[1] for w in WINDOWS.values())
    pos = estimation_positions(p, earlier)
    alpha, beta, sd, n, resid = fit_market_model(R[pos], m[pos])
    ev = np.arange(p + lo, p + hi + 1)
    ar = R[ev] - alpha - beta * m[ev][:, None]
    enough = n >= MIN_EST_OBS
    ar[:, ~enough] = np.nan
    cars = {name: car_from(ar, a, b, lo) for name, (a, b) in WINDOWS.items()}
    return EventResult(
        tickers=list(tickers) if tickers is not None else list(range(R.shape[1])),
        p=p, est_pos=pos, alpha=alpha, beta=beta, sd=sd, n_est=n, resid=resid,
        ar=ar, days=list(range(lo, hi + 1)), cars=cars,
    )
