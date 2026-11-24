"""High minus low exposure portfolios and their test statistics."""
import numpy as np
from scipy import stats


def exposure_groups(score):
    """Boolean masks for the top and bottom third of an exposure score.

    Cut points are the 1/3 and 2/3 quantiles. Ties at a cut point stay together,
    so the groups can differ in size.
    """
    score = np.asarray(score, dtype=float)
    lo_cut, hi_cut = np.nanquantile(score, [1 / 3, 2 / 3])
    return score >= hi_cut, score <= lo_cut


def _daily_series(resid, mask):
    """Equal weighted mean of the residuals of the firms in mask, day by day."""
    block = resid[:, mask]
    with np.errstate(invalid="ignore"):
        return np.nanmean(block, axis=1)


def portfolio_test(resid, car, window_len, high, low):
    """Test the mean CAR of the high group, the low group and their difference.

    resid is the (days, firms) matrix of estimation window residuals, car the CAR
    of each firm over the event window. Firms with a missing CAR are left out.
    The standard error comes from the day to day spread of the portfolio's
    residual over the estimation window, scaled by the square root of the window
    length, so firms reacting together on the same day are not counted twice.
    """
    ok = ~np.isnan(car)
    hi, lo = high & ok, low & ok
    series = {"high": _daily_series(resid, hi), "low": _daily_series(resid, lo)}
    series["diff"] = series["high"] - series["low"]
    means = {"high": car[hi].mean(), "low": car[lo].mean()}
    means["diff"] = means["high"] - means["low"]
    out = {"n_high": int(hi.sum()), "n_low": int(lo.sum())}
    for key in ("high", "low", "diff"):
        s = series[key]
        s = s[~np.isnan(s)]
        se = s.std(ddof=1) * np.sqrt(window_len)
        t = means[key] / se
        out[f"car_{key}"] = means[key]
        out[f"se_{key}"] = se
        out[f"t_{key}"] = t
        out[f"p_{key}"] = 2 * stats.t.sf(abs(t), len(s) - 1)
    out["pos_high"] = float((car[hi] > 0).mean())
    out["pos_low"] = float((car[low & ok] > 0).mean())
    out["median_diff"] = float(np.median(car[hi]) - np.median(car[low & ok]))
    w = stats.ttest_ind(car[hi], car[low & ok], equal_var=False)
    out["welch_t"], out["welch_p"] = float(w.statistic), float(w.pvalue)
    return out


def hml_car(car, high, low):
    """Mean CAR of the high group minus the mean CAR of the low group."""
    ok = ~np.isnan(car)
    return car[high & ok].mean() - car[low & ok].mean()
