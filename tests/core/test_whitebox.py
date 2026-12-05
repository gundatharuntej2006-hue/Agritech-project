# tests/core/test_whitebox.py -- white-box tests: internal logic of trend, shrinkage, CV, IMD features, IO
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.stats import theilslopes
from sklearn.linear_model import LinearRegression

from core.features import edd, imd_departures, imd_features, IMD_NORM
from core.imd import read_grid
from core.model import SHRINK, Shrunk, cv_table, fit
from core.trend import rolling_trend

ROOT = Path(__file__).resolve().parents[2]


# ---------- trend (Stage A)
def series(ys, y0=2000):
    return pd.DataFrame({"crop_year": np.arange(y0, y0 + len(ys)), "yield_t_ha": np.asarray(ys, float)})


def test_trend_blend_formula_by_hand():
    g = series([1.0, 1.2, 1.1, 1.4, 1.3, 1.6, 1.5])
    out = rolling_trend(g)
    t, past = 2006, g[g.crop_year < 2006]
    s, c = theilslopes(past.yield_t_ha, past.crop_year)[:2]
    line = np.clip(c + s * t, 0.3 * past.yield_t_ha.mean(), 3 * past.yield_t_ha.mean())
    assert np.isclose(out.iloc[6], 0.3 * line + 0.7 * past.yield_t_ha.iloc[-3:].mean())


def test_trend_w_long_1_is_pure_theil_sen():
    g = series([1, 2, 3, 4, 5, 6, 7])
    assert np.isclose(rolling_trend(g, w_long=1.0).iloc[6], 7.0)      # exact line continues


def test_trend_needs_min_points_and_uses_only_past():
    g = series([1, 2, 3, 4, 5, 6, 7])
    out = rolling_trend(g)
    assert out.iloc[:5].isna().all() and out.iloc[5:].notna().all()
    g2 = g.copy(); g2.loc[6, "yield_t_ha"] = 999                          # change the future only
    assert np.allclose(rolling_trend(g2).iloc[:6].dropna(), out.iloc[:6].dropna())


def test_trend_clip_stops_runaway():
    g = series([1, 1, 1, 1, 1, 50])
    assert rolling_trend(g, w_long=1.0).dropna().max() <= 3 * 1.0 + 1e-9


# ---------- shrinkage and CV
def test_shrunk_scales_predictions():
    X = np.arange(10.0).reshape(-1, 1); base = LinearRegression().fit(X, 2 * X.ravel())
    assert np.allclose(Shrunk(base, 0.5).predict(X), X.ravel())


def toy_panel(n_years=15, n_pts=6, seed=0):
    rng = np.random.default_rng(seed)
    rows = [{"point_id": p, "crop_year": 2001 + y, "x": rng.normal(), "season": "Kharif"}
            for p in range(n_pts) for y in range(n_years)]
    d = pd.DataFrame(rows); d["a"] = 0.3 * d.x + rng.normal(0, 0.1, len(d))
    return d


def test_cv_table_has_every_shrink_and_k1_matches_manual():
    d = toy_panel()
    cv = cv_table(d, folds=[(2010, range(2011, 2016))], candidates=["ridge"], feature_sets={"w": ["x"]})
    assert set(cv) == {("ridge", "w", k) for k in SHRINK}
    m, med = fit("ridge", ["x"], d[d.crop_year <= 2010])
    va = d[d.crop_year > 2010]
    assert np.isclose(cv[("ridge", "w", 1.0)], np.mean(np.abs(va.a - m.predict(va[["x"]]))))


def test_fit_winsorises_with_training_quantiles_only():
    d = toy_panel(n_pts=40); d.loc[0, "a"] = 1e6       # one absurd value among 600 rows (1% clip needs n >~ 200)
    m, _ = fit("ridge", ["x"], d)
    assert abs(m.predict(pd.DataFrame({"x": [0.0]}))[0]) < 1.0


# ---------- IMD features
def imd_window(rain, tmax=30.0, tmin=20.0, start="2015-06-01"):
    idx = pd.date_range(start, periods=len(rain))
    return pd.DataFrame({"rain": rain, "tmax": tmax, "tmin": tmin}, index=idx)


def test_imd_counts_and_dry_spell():
    rain = np.zeros(30); rain[[0, 5, 6]] = [3.0, 70.0, 2.5]; rain[20:] = 1.0   # 1 mm < 2.5 = dry
    f = imd_features(imd_window(rain))
    assert f["imd_n_rain"] == 3 and f["imd_n_heavy"] == 1
    assert f["imd_d_max"] == 23                                            # days 7..29
    assert np.isclose(f["imd_p_tot"], rain.sum())


def test_imd_monthly_values_and_missing_months():
    rain = np.r_[np.full(30, 1.0), np.full(31, 2.0)]                     # June, July
    f = imd_features(imd_window(rain, tmax=np.r_[np.full(30, 30.0), np.full(31, 34.0)]))
    assert np.isclose(f["imd_p_m1"], 30) and np.isclose(f["imd_p_m2"], 62)
    assert np.isclose(f["imd_tx_m2"], 34) and np.isnan(f["imd_p_m3"])


def test_imd_heat_and_edd_match_core_edd():
    tx = np.full(10, 40.0); tn = np.full(10, 32.0)
    f = imd_features(imd_window(np.zeros(10), tmax=tx, tmin=tn))
    assert f["imd_n_heat"] == 10 and np.isclose(f["imd_edd30"], edd(tx, tn).sum())


def test_imd_departures_formulas():
    df = pd.DataFrame([{"point_id": 1, "season": "Kharif", "imd_p_tot": 600.0, "imd_tmax": 33.0,
                        **{f"imd_p_m{k}": 100.0 for k in range(1, 6)},
                        **{f"imd_tx_m{k}": 31.0 for k in range(1, 6)}}])
    mu = pd.DataFrame([{"point_id": 1, "season": "Kharif", **{f"mu_{c}": 0.0 for c in IMD_NORM}}])
    mu["mu_imd_p_tot"], mu["mu_imd_tmax"], mu["mu_imd_p_m1"], mu["mu_imd_tx_m1"] = 500.0, 32.0, 90.0, 30.0
    r = imd_departures(df, mu).iloc[0]
    assert np.isclose(r.imd_p_anom, 20.0) and np.isclose(r.imd_tx_anom, 1.0)
    assert np.isclose(r.imd_p_m1_anom, 10 / 100) and np.isclose(r.imd_tx_m1_anom, 1.0)


def test_imd_departures_refuses_duplicate_normals():
    df = pd.DataFrame([{"point_id": 1, "season": "Kharif", "imd_p_tot": 1.0, "imd_tmax": 1.0,
                        **{f"imd_p_m{k}": 1.0 for k in range(1, 6)}, **{f"imd_tx_m{k}": 1.0 for k in range(1, 6)}}])
    mu = pd.DataFrame([{"point_id": 1, "season": "Kharif", **{f"mu_{c}": 1.0 for c in IMD_NORM}}] * 2)
    with pytest.raises(pd.errors.MergeError):
        imd_departures(df, mu)


# ---------- IMD binary reader
def test_read_grid_layout_and_missing(tmp_path):
    a = np.zeros((2, 3, 4), "<f4"); a[0, 1, 2] = -999; a[1, 2, 3] = 150.0
    f = tmp_path / "r.grd"; a.tofile(f)
    r = read_grid(f, 3, 4, "low")
    assert r.shape == (2, 3, 4) and np.isnan(r[0, 1, 2]) and r[1, 2, 3] == 150.0   # heavy rain kept
    t = a.copy(); t[0, 0, 0] = 99.9; t[1, 2, 3] = 25.0; t.tofile(f)
    r = read_grid(f, 3, 4, "high")
    assert np.isnan(r[0, 0, 0]) and r[1, 2, 3] == 25.0


# ---------- IO: every JSON write states its encoding (Windows default is not UTF-8)
def test_all_json_writes_are_utf8():
    bad = [f"{p.name}:{i}" for p in (ROOT / "pipeline").glob("*.py")
           for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
           if re.search(r'open\([^)]*"w"', line) and "encoding" not in line]
    assert not bad, bad
