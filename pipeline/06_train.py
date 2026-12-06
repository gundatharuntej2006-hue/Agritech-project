# pipeline/06_train.py -- A6 Experiment 1, A7 Stage A trend, Rabi check, A8 CV model selection
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import yaml
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.preprocessing import OrdinalEncoder

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.model import F19, FOLDS, ID, ID_CODES, add_trend, cv_table

cfg = yaml.safe_load(open("config/config.yaml"))
TE = cfg["years"]["train_end"]
t0 = time.time()

panel = pd.read_parquet("data/processed/panel.parquet")
enc = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
panel[ID_CODES] = enc.fit_transform(panel[ID])


# ---- A6 Experiment 1: direct regression of raw yield (t/ha) on the same split
def r2_mae(y, yhat):
    y, yhat = np.asarray(y), np.asarray(yhat)
    return {"r2": float(1 - ((y - yhat) ** 2).sum() / ((y - y.mean()) ** 2).sum()),
            "mae": float(np.abs(y - yhat).mean())}


tr, te = panel[panel.crop_year <= TE], panel[panel.crop_year > TE]
smean = tr.groupby("series_id").yield_t_ha.mean()
te = te[te.series_id.isin(smean.index)]  # same rows for all three predictors
exp1 = {"series_mean": r2_mae(te.yield_t_ha, te.series_id.map(smean)), "rows": len(te)}
for key, feats in {"identity_only": ID_CODES, "identity_weather": ID_CODES + F19}.items():
    m = HistGradientBoostingRegressor(random_state=42,
                                      categorical_features=[f in ID_CODES for f in feats])
    m.fit(tr[feats], tr.yield_t_ha)
    exp1[key] = r2_mae(te.yield_t_ha, m.predict(te[feats]))
print("Experiment 1:", exp1)

# ---- A7 Stage A: rolling-origin trend and log-ratio anomaly
panel = add_trend(panel)
n_with_series = len(panel)
panel = panel.dropna(subset=["y_trend"])
print(f"trend available for {len(panel)} of {n_with_series} rows ({time.time() - t0:.0f}s)")

# ---- Rabi alignment check (guide A4.3): wheat anomaly vs same-year and previous-year window
sf = pd.read_parquet("data/processed/season_features.parquet")
rabi = sf[sf.season == "Rabi"][["point_id", "crop_year", "p_anom", "t_anom"]]
prev = rabi.assign(crop_year=rabi.crop_year + 1).rename(columns={"p_anom": "p_prev", "t_anom": "t_prev"})
w = (panel[(panel.crop == "Wheat") & (panel.season == "Rabi")][["point_id", "crop_year", "a"]]
     .merge(rabi, on=["point_id", "crop_year"]).merge(prev, on=["point_id", "crop_year"]))
rabi_check = {"rows": len(w),
              "corr_a_t_anom_NovY_MarY1": float(w.a.corr(w.t_anom)),
              "corr_a_t_anom_NovY-1_MarY": float(w.a.corr(w.t_prev)),
              "corr_a_p_anom_NovY_MarY1": float(w.a.corr(w.p_anom)),
              "corr_a_p_anom_NovY-1_MarY": float(w.a.corr(w.p_prev))}
print("Rabi check:", rabi_check)

# ---- A8 Stage B model selection: CV inside training years only
train = panel[panel.crop_year <= TE]
cv = cv_table(train)
best_name, best_set, best_k = min(cv, key=cv.get)  # chosen WITHOUT touching the hold-out years
base_cv = float(np.mean([train[train.crop_year.isin(v)].a.abs().mean() for _, v in FOLDS]))
for k, v in sorted(cv.items(), key=lambda kv: kv[1])[:12]:
    print(f"  {k[0]:7s} {k[1]:15s} x{k[2]:<5} CV MAE {v:.4f}  CV skill {100 * (1 - v / base_cv):+.2f}%")
print(f"baseline CV MAE {base_cv:.4f}; chosen: {best_name} | {best_set} | shrink {best_k}  ({time.time() - t0:.0f}s)")

panel.to_parquet("data/processed/panel_model.parquet", index=False)
joblib.dump({"enc": enc, "cv": cv, "best_name": best_name, "best_set": best_set, "best_k": best_k, "base_cv": base_cv,
             "experiment1": exp1, "rabi_check": rabi_check},
            "data/processed/train_state.joblib")
