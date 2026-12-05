# pipeline/07_evaluate.py -- A9: hold-out evaluation (opened ONCE) + further experiments
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.features import IMD_NORM, compute_normals, departures_df, imd_departures
from core.model import (FEATURE_SETS, FV2, ID, ID_CODES, add_trend, boot_skill, fit,
                        grouped_importance, predict, skill)

cfg = yaml.safe_load(open("config/config.yaml"))
TE, MIN_YEARS = cfg["years"]["train_end"], cfg["filters"]["min_series_years"]
t0 = time.time()
st = joblib.load("data/processed/train_state.joblib")
NAME, feats, K = st["best_name"], FEATURE_SETS[st["best_set"]], st["best_k"]
panel = pd.read_parquet("data/processed/panel_model.parquet")
train, test = panel[panel.crop_year <= TE], panel[panel.crop_year > TE]

# ---- headline hold-out result
model, medians = fit(NAME, feats, train, shrink=K)
test = predict(model, medians, feats, test)  # opened ONCE
test["y_hat"] = test.y_trend * np.exp(test.a_hat)
yield_mae_trend = float((test.yield_t_ha - test.y_trend).abs().mean())
yield_mae_model = float((test.yield_t_ha - test.y_hat).abs().mean())
headline = {"rows": len(test), "mae_base": float(test.err_base.mean()),
            "mae_model": float(test.err_model.mean()), "skill": skill(test),
            "skill_ci_district": boot_skill(test),
            "r2_anomaly": float(1 - ((test.a - test.a_hat) ** 2).sum()
                                / ((test.a - test.a.mean()) ** 2).sum()),
            "yield_mae_trend": yield_mae_trend, "yield_mae_model": yield_mae_model,
            "yield_gain": 1 - yield_mae_model / yield_mae_trend}
print("hold-out:", headline)


def groups_skill(col):
    return [{col: k, "n": len(d), "skill": skill(d), "ci": boot_skill(d)}
            for k, d in test.groupby(col) if len(d) >= 200]


per_crop, per_season = groups_skill("crop"), groups_skill("season")

# ---- ablation: same learner and shrink, chosen model's features split into identity and weather parts
W = [f for f in feats if f not in ID_CODES]
ablation = []
for set_name, fs in {"identity_only": [f for f in feats if f in ID_CODES], "weather_only": W,
                     "identity_weather": feats}.items():
    m, med = fit(NAME, fs, train, shrink=K)
    d = predict(m, med, fs, test)
    ablation.append({"set": set_name, "mae": float(d.err_model.mean()),
                     "skill": skill(d), "ci": boot_skill(d)})
print(f"ablation done ({time.time() - t0:.0f}s)")

importance = grouped_importance(model, test[feats].fillna(medians), test.a)

# ---- spatial resolution: state-level panel vs district panel of the same size
raw = pd.read_parquet("data/processed/panel.parquet")
keys = ["state", "crop", "season", "crop_year"]
num = [f for f in feats if f in raw and f not in ID_CODES]  # features of the chosen model
agg = raw.groupby(keys)[["area_ha", "production_t"]].sum()
for c in num:  # area-weighted mean of district features (ignoring missing values)
    w = raw.area_ha.where(raw[c].notna())
    agg[c] = (raw[c] * w).groupby([raw[k] for k in keys]).sum() / w.groupby([raw[k] for k in keys]).sum()
sp = agg.reset_index()
sp["yield_t_ha"] = sp.production_t / sp.area_ha
sp["district"] = "(state)"
sp["point_id"] = sp.state  # cluster id for the bootstrap
sp[ID_CODES] = st["enc"].transform(sp[ID])
sp["series_id"] = sp[["state", "crop", "season"]].agg("|".join, axis=1)
sp = sp[sp.groupby("series_id").crop_year.transform("nunique") >= MIN_YEARS]
sp = add_trend(sp).dropna(subset=["y_trend"])
s_tr, s_te = sp[sp.crop_year <= TE], sp[sp.crop_year > TE]
m, med = fit(NAME, feats, s_tr, shrink=K)
s_te = predict(m, med, feats, s_te)
rng = np.random.default_rng(42)
sub = []
for _ in range(10):  # district model on random subsamples of the state panel's size
    tr_s = train.sample(n=min(len(s_tr), len(train)), random_state=int(rng.integers(1e9)))
    te_s = test.sample(n=min(len(s_te), len(test)), random_state=int(rng.integers(1e9)))
    m2, med2 = fit(NAME, feats, tr_s, shrink=K)
    sub.append(skill(predict(m2, med2, feats, te_s)))
spatial = {"district": {"rows_train": len(train), "rows_test": len(test),
                        "skill": headline["skill"], "ci": headline["skill_ci_district"]},
           "district_subsampled": {"rows_train": len(s_tr), "rows_test": len(s_te),
                                   "repeats": 10, "skill_mean": float(np.mean(sub)),
                                   "skill_min": float(np.min(sub)), "skill_max": float(np.max(sub))},
           "state": {"rows_train": len(s_tr), "rows_test": len(s_te), "skill": skill(s_te),
                     "ci": boot_skill(s_te, by="state"), "mae": float(s_te.err_model.mean())}}
print(f"spatial: {spatial} ({time.time() - t0:.0f}s)")

# ---- leave-one-year-out: trend and normals refitted without year t
sf = pd.read_parquet("data/processed/season_features.parquet")
imd = pd.read_parquet("data/processed/imd_features.parquet")
base = raw.copy()
base[ID_CODES] = st["enc"].transform(base[ID])
rows = []
for t in range(2002, cfg["years"]["end"] + 1):
    others = add_trend(base[base.crop_year != t])          # history without year t
    held = panel[panel.crop_year == t]                      # trend of t uses only years < t
    d = pd.concat([others, held[others.columns]]).dropna(subset=["y_trend"])
    d = departures_df(d, compute_normals(sf, sf.crop_year != t))
    mu_imd = (imd[imd.crop_year != t].groupby(["point_id", "season"])[IMD_NORM]
              .mean().add_prefix("mu_").reset_index())
    d = imd_departures(d, mu_imd)                           # IMD normals also without year t
    m, med = fit(NAME, feats, d[d.crop_year != t], shrink=K)
    rows.append(predict(m, med, feats, d[d.crop_year == t])
                [["state", "district", "crop", "season", "crop_year", "point_id",
                  "a", "a_hat", "err_model", "err_base"]])
    print(f"  LOYO {t}: skill {skill(rows[-1]):+.4f} ({time.time() - t0:.0f}s)")
lo = pd.concat(rows)
loyo = {"skill": skill(lo), "ci": boot_skill(lo, by="crop_year"),
        "per_year": [{"year": int(y), "n": len(d), "skill": skill(d)} for y, d in lo.groupby("crop_year")]}
print("LOYO:", loyo["skill"], loyo["ci"])

joblib.dump({"model": model, "medians": medians, "feats": feats, "test": test,
             "headline": headline, "per_crop": per_crop, "per_season": per_season,
             "ablation": ablation, "importance": importance, "spatial": spatial, "loyo": loyo, "loyo_rows": lo},
            "data/processed/eval_state.joblib")
print(f"done ({time.time() - t0:.0f}s)")
