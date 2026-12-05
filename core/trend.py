# core/trend.py -- Stage A: robust trend, each year predicted ONLY from earlier years
import numpy as np
import pandas as pd
from scipy.stats import theilslopes


def rolling_trend(g, min_pts=5, lag=1, w_long=0.3, k_recent=3):
    """g: one series. lag=1 uses years < t; lag=2 respects a one-year data delay.
    Trend = w_long * Theil-Sen line + (1 - w_long) * mean of the last k_recent known years.
    w_long=0.3, k_recent=3 were chosen on 2007-2015 only (MAE|a| 0.264 -> 0.235); w_long=1 gives v1."""
    yrs, ys = g.crop_year.to_numpy(), g.yield_t_ha.to_numpy()
    out = np.full(len(g), np.nan)
    for i, t in enumerate(yrs):
        m = yrs <= t - lag
        if m.sum() >= min_pts:
            slope, icpt = theilslopes(ys[m], yrs[m])[:2]
            mean = ys[m].mean()
            line = np.clip(icpt + slope * t, 0.3 * mean, 3.0 * mean)  # no runaway trends
            out[i] = w_long * line + (1 - w_long) * ys[m][-k_recent:].mean()
    return pd.Series(out, index=g.index)
