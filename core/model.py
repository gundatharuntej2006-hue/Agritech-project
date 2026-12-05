# core/model.py -- Stage B modelling helpers shared by pipeline steps 06-07 and tests
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from core.trend import rolling_trend

F19 = ["t_mean", "t_max", "t_min", "t_p95_max", "dtr", "p_tot", "n_rain", "n_heavy", "d_max",
       "cv_p", "gdd", "n_heat", "n_cold", "p_anom", "t_anom", "gdd_anom", "rh", "ws", "srad"]
FV2 = F19 + ["edd30", "et0", "wb", "wb_anom", "gwet", "gwet_anom"]
ID = ["crop", "season", "state"]
ID_CODES = [c + "_code" for c in ID]
FIMD = ["imd_p_tot", "imd_n_rain", "imd_n_heavy", "imd_d_max", "imd_cv_p", "imd_tmax", "imd_tmin",
        "imd_edd30", "imd_n_heat", "imd_p_anom", "imd_tx_anom"]          # IMD district-area averages
FMON = [f"imd_p_m{k}_anom" for k in range(1, 6)] + [f"imd_tx_m{k}_anom" for k in range(1, 6)]  # timing
FEATURE_SETS = {"weather19": F19, "weather_v2": FV2, "id+weather_v2": ID_CODES + FV2,
                "id+v2+imd": ID_CODES + FV2 + FIMD, "id+v2+imd+monthly": ID_CODES + FV2 + FIMD + FMON}
FOLDS = [(2006, range(2007, 2010)), (2009, range(2010, 2013)), (2012, range(2013, 2016))]
GROUPS = {"heat": ["t_max", "t_p95_max", "n_heat", "edd30", "imd_tmax", "imd_edd30", "imd_n_heat", "imd_tx_anom"],
          "water": ["p_tot", "n_rain", "n_heavy", "d_max", "cv_p", "p_anom", "wb", "wb_anom",
                    "imd_p_tot", "imd_n_rain", "imd_n_heavy", "imd_d_max", "imd_cv_p", "imd_p_anom"],
          "thermal_time": ["t_mean", "gdd", "gdd_anom", "t_anom"],
          "cold": ["t_min", "n_cold", "imd_tmin"], "soil": ["gwet", "gwet_anom"],
          "atmosphere": ["rh", "ws", "srad", "et0", "dtr"], "timing": FMON}


def hgb(feats):
    return HistGradientBoostingRegressor(
        loss="absolute_error", learning_rate=0.05, max_iter=400, max_leaf_nodes=31,
        min_samples_leaf=200, l2_regularization=1.0, random_state=42,
        categorical_features=[f in ID_CODES for f in feats])


CANDIDATES = {
    "ridge": lambda f: make_pipeline(StandardScaler(), Ridge(alpha=10.0)),
    "rf": lambda f: RandomForestRegressor(n_estimators=300, max_depth=16, min_samples_leaf=50,
                                          max_features=0.5, n_jobs=-1, random_state=42),
    "hgb_l1": hgb}


SHRINK = (0.25, 0.5, 0.75, 1.0)  # weak signal: scaled-down predictions often have lower MAE


class Shrunk(BaseEstimator, RegressorMixin):
    """Fitted learner whose predictions are multiplied by k (chosen by CV, training years only)."""
    def __init__(self, base=None, k=1.0):
        self.base, self.k = base, k
        self.base_, self.k_ = base, k

    def predict(self, X):
        return self.k * self.base.predict(X)


def add_trend(panel):
    """Stage A: rolling-origin Theil-Sen trend per series, then log-ratio anomaly a."""
    panel = panel.sort_values(["series_id", "crop_year"]).copy()
    panel["y_trend"] = (panel.groupby("series_id", group_keys=False)[["crop_year", "yield_t_ha"]]
                        .apply(rolling_trend))
    panel["a"] = np.log(panel.yield_t_ha / panel.y_trend)
    return panel


def fit(name, feats, train, shrink=1.0):
    """Fit learner `name` on `train`: median fill + winsorised target, both from train only."""
    medians = train[feats].median()
    lo, hi = train.a.quantile([0.01, 0.99])
    model = CANDIDATES[name](feats).fit(train[feats].fillna(medians), train.a.clip(lo, hi))
    return Shrunk(model, shrink), medians


def predict(model, medians, feats, d):
    d = d.copy()
    d["a_hat"] = model.predict(d[feats].fillna(medians))
    d["err_model"] = (d.a - d.a_hat).abs()
    d["err_base"] = d.a.abs()  # baseline: a_hat = 0 (season lands on its own trend)
    return d


def skill(d):
    return float(1 - d.err_model.sum() / d.err_base.sum())


def boot_skill(d, by="point_id", n=1000, seed=42):
    """95% CI by resampling whole clusters (districts or years)."""
    s = d.groupby(by).agg(m=("err_model", "sum"), b=("err_base", "sum"))
    idx = np.random.default_rng(seed).integers(0, len(s), size=(n, len(s)))
    sk = 1 - s.m.to_numpy()[idx].sum(1) / s.b.to_numpy()[idx].sum(1)
    return np.percentile(sk, [2.5, 97.5]).tolist()


def cv_table(train, folds=FOLDS, candidates=CANDIDATES, feature_sets=FEATURE_SETS, shrink=SHRINK):
    """Expanding-window CV MAE for every learner x feature set x shrink factor, `train` rows only."""
    out = {}
    for name in candidates:
        for set_name, feats in feature_sets.items():
            errs = {k: [] for k in shrink}
            for last, val_years in folds:
                tr = train[train.crop_year <= last]
                va = train[train.crop_year.isin(val_years)]
                m, med = fit(name, feats, tr)
                p = m.predict(va[feats].fillna(med))
                for k in shrink:
                    errs[k].append(float(np.mean(np.abs(va.a - k * p))))
            for k in shrink:
                out[(name, set_name, k)] = float(np.mean(errs[k]))
    return out


def grouped_importance(model, X, y, groups=GROUPS, n_rep=5, seed=42):
    """MAE increase when a whole group of related features is scrambled together."""
    rng = np.random.default_rng(seed)
    base = np.mean(np.abs(y - model.predict(X)))
    out = {}
    for g, cols in groups.items():
        cols = [c for c in cols if c in X]
        if not cols:
            out[g] = None
            continue
        inc = []
        for _ in range(n_rep):
            Xp = X.copy()
            Xp[cols] = X[cols].to_numpy()[rng.permutation(len(X))]
            inc.append(np.mean(np.abs(y - model.predict(Xp))) - base)
        out[g] = float(np.mean(inc))
    return out
