"""Season features from a daily weather file - the simulator path (guide B2, A.11).

Uses only Role A's core functions, so a zero shift reproduces the features stored in panel_ui.
Daily files hold the NASA POWER columns (T2M, T2M_MAX, T2M_MIN, PRECTOTCORR, ...) and, since
model v3, the IMD district averages IMD_rain / IMD_tmax / IMD_tmin. Shifts apply to both sources.
"""
import pandas as pd

from core.features import add_departures, season_features
from core.seasons import window

try:  # model v3 (IMD gridded data); absent in older core versions
    from core.features import imd_departures, imd_features
except ImportError:  # pragma: no cover
    imd_departures = imd_features = None

IMD_COLS = {"IMD_rain": "rain", "IMD_tmax": "tmax", "IMD_tmin": "tmin"}


def recompute(daily, lat, point_id, season, year, normals, imd_normals=None, dt=0.0, dp=0.0):
    """All weather features of one (point, season, year), after adding dt degC to every
    temperature column and scaling every rainfall column by (1 + dp/100)."""
    s, e = window(season, year)
    w = daily.loc[s:e].copy()
    for c in ("T2M", "T2M_MAX", "T2M_MIN", "IMD_tmax", "IMD_tmin"):
        if c in w:
            w[c] += dt
    for c in ("PRECTOTCORR", "IMD_rain"):
        if c in w:
            w[c] *= 1 + dp / 100
    f = add_departures(season_features(w, lat), normals, point_id, season)
    if imd_normals is not None and imd_features is not None and set(IMD_COLS) <= set(w.columns):
        g = imd_features(w[list(IMD_COLS)].rename(columns=IMD_COLS))
        row = imd_departures(pd.DataFrame([{"point_id": point_id, "season": season, **g}]), imd_normals)
        f.update({k: v for k, v in row.iloc[0].items() if k.startswith("imd_")})
    return f


def needs_imd(features):
    return any(k.startswith("imd_") for k in features)
