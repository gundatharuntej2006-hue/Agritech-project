"""Step B3 - demo fixtures with the EXACT contract of model v3 (guide v2.1 + Role A v3 update).

Writes artifacts_demo/ (Role A's files, guide section 4.1) and artifacts_demo/insights/ (Role C's
files plus Role D's districts.geojson, section 4.2) so Role B, C and D can build and test before
the real model exists.

v3 = NASA POWER features + IMD gridded rain/temperature (imd_normals.parquet, IMD_* daily columns)
+ monthly timing features + CV-chosen prediction shrink (core.model.Shrunk).

EVERYTHING HERE IS SYNTHETIC: 2 states, 3 districts, 3 crops, made-up weather and yields.
metrics.json and insights.json carry "is_demo": true, the API reports status "demo" and the UI
shows a banner. NEVER copy any number from these files into the report or slides.

    py scripts/make_demo_artifacts.py                 # -> artifacts_demo/
    py scripts/make_demo_artifacts.py some/dir        # -> some/dir
    py scripts/make_demo_artifacts.py some/dir --quick   # ridge only (tests; seconds)
"""
import datetime as dt
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sklearn.ensemble import HistGradientBoostingRegressor  # noqa: E402
from sklearn.preprocessing import OrdinalEncoder  # noqa: E402

from backend.app.weather import recompute  # noqa: E402  (the API simulator's code path)
from core.features import (IMD_NORM, compute_normals, departures_df, imd_departures,  # noqa: E402
                           imd_features, season_features)
from core.model import (CANDIDATES, F19, FEATURE_SETS, FIMD, FMON, FV2, ID, ID_CODES,  # noqa: E402
                        add_trend, boot_skill, cv_table, fit, grouped_importance, predict, skill)
from core.seasons import window  # noqa: E402

DEMO_VERSION = "demo-3.0.0"     # never equal to a real model version (real v3 = "3.0.0")
Y0, Y1, TRAIN_END = 1997, 2020, 2015
MIN_GROUP_ROWS = 10             # real pipeline: 200 test rows per crop/season; the demo is tiny
POINTS = [  # point_id, state, district, lat, lon
    (0, "Karnataka", "Mandya", 12.52, 76.90),
    (1, "Karnataka", "Mysuru", 12.30, 76.64),
    (2, "Maharashtra", "Pune", 18.52, 73.86)]
CROPS = {  # crop: (base yield t/ha, seasons grown)
    "Rice": (2.6, ["Kharif", "Rabi"]),
    "Ragi": (1.7, ["Kharif"]),
    "Wheat": (2.0, ["Rabi"])}
SEASONS_USED = ["Kharif", "Rabi"]
SCEN = {"T+1": (1, 0), "T+2": (2, 0), "P-20": (0, -20), "P+20": (0, 20), "T+2,P-20": (2, -20)}
DROUGHT = [2002, 2009, 2014, 2015]

META = {  # name: (unit, group, description) - same table as pipeline/08_export.py
    "t_mean": ("°C", "thermal", "Mean daily temperature"),
    "t_max": ("°C", "thermal", "Mean daily maximum temperature"),
    "t_min": ("°C", "thermal", "Mean daily minimum temperature"),
    "t_p95_max": ("°C", "thermal", "95th percentile of daily maximum (hottest days)"),
    "dtr": ("°C", "thermal", "Mean day-night temperature range"),
    "p_tot": ("mm", "water", "Total rainfall"),
    "n_rain": ("days", "water", "Rainy days (>= 1 mm)"),
    "n_heavy": ("days", "water", "Heavy-rain days (>= 50 mm)"),
    "d_max": ("days", "water", "Longest dry spell (< 1 mm)"),
    "cv_p": ("-", "water", "Coefficient of variation of monthly rainfall"),
    "gdd": ("°C·day", "thermal_time", "Growing degree days, 10-30 °C"),
    "n_heat": ("days", "thermal_time", "Days with Tmax > 35 °C"),
    "n_cold": ("days", "thermal_time", "Nights with Tmin < 10 °C"),
    "p_anom": ("%", "departures", "Rainfall departure from the training-era normal"),
    "t_anom": ("°C", "departures", "Temperature departure from the training-era normal"),
    "gdd_anom": ("%", "departures", "GDD departure from the training-era normal"),
    "rh": ("%", "atmosphere", "Mean relative humidity at 2 m"),
    "ws": ("m/s", "atmosphere", "Mean wind speed at 2 m"),
    "srad": ("MJ/m²/day", "atmosphere", "Mean all-sky surface solar radiation"),
    "edd30": ("°C·day", "extensions", "Extreme degree days above 30 °C (single sine)"),
    "et0": ("mm", "extensions", "FAO-56 reference evapotranspiration, season total"),
    "wb": ("mm", "extensions", "Water balance: rainfall minus ET0"),
    "wb_anom": ("mm", "extensions", "Water-balance departure from the training-era normal"),
    "gwet": ("0-1", "extensions", "Root-zone soil wetness"),
    "gwet_anom": ("0-1", "extensions", "Soil-wetness departure from the training-era normal"),
    "imd_p_tot": ("mm", "imd", "IMD gridded rainfall, district-area mean, season total"),
    "imd_n_rain": ("days", "imd", "IMD rainy days (>= 2.5 mm)"),
    "imd_n_heavy": ("days", "imd", "IMD heavy-rain days (>= 64.5 mm)"),
    "imd_d_max": ("days", "imd", "IMD longest dry spell (< 2.5 mm)"),
    "imd_cv_p": ("-", "imd", "IMD coefficient of variation of monthly rainfall"),
    "imd_tmax": ("°C", "imd", "IMD gridded mean daily maximum temperature"),
    "imd_tmin": ("°C", "imd", "IMD gridded mean daily minimum temperature"),
    "imd_edd30": ("°C·day", "imd", "IMD extreme degree days above 30 °C"),
    "imd_n_heat": ("days", "imd", "IMD days with Tmax > 35 °C"),
    "imd_p_anom": ("%", "imd", "IMD rainfall departure from the training-era normal"),
    "imd_tx_anom": ("°C", "imd", "IMD Tmax departure from the training-era normal"),
    **{f"imd_p_m{k}_anom": ("-", "timing", f"Month {k} of season: rainfall departure / (normal + 10 mm)")
       for k in range(1, 6)},
    **{f"imd_tx_m{k}_anom": ("°C", "timing", f"Month {k} of season: Tmax departure from normal")
       for k in range(1, 6)}}
IMD_COLS = {"IMD_rain": "rain", "IMD_tmax": "tmax", "IMD_tmin": "tmin"}


def make_daily(rng, lat):
    """Synthetic daily weather with POWER column names + IMD_rain/IMD_tmax/IMD_tmin, 1997-2021."""
    idx = pd.date_range(f"{Y0}-01-01", "2021-12-31", freq="D")
    n, doy, yr, mon = len(idx), idx.day_of_year.to_numpy(), idx.year.to_numpy(), idx.month.to_numpy()
    years = np.arange(Y0, 2022)
    t_year = dict(zip(years, rng.normal(0, 0.7, len(years))))
    p_year = dict(zip(years, rng.lognormal(0, 0.35, len(years))))
    for y in DROUGHT:                           # make the IMD drought years dry in the demo too
        p_year[y] *= 0.55
    monsoon = ((mon >= 6) & (mon <= 9)).astype(float)
    t = (26 - 0.15 * (lat - 12) + 3.5 * np.sin(2 * np.pi * (doy - 75) / 365) - 1.5 * monsoon
         + 0.025 * (yr - Y0) + np.vectorize(t_year.get)(yr) + rng.normal(0, 0.9, n))
    wet_p = 0.06 + 0.55 * monsoon + 0.12 * np.isin(mon, [10, 11])
    rain = np.where(rng.random(n) < wet_p, rng.gamma(0.9, 11, n), 0.0) * np.vectorize(p_year.get)(yr)
    d = pd.DataFrame({
        "T2M": t,
        "T2M_MAX": t + 6 - 2 * monsoon + rng.normal(0, 0.8, n),
        "T2M_MIN": t - 6 + 2 * monsoon + rng.normal(0, 0.8, n),
        "PRECTOTCORR": rain,
        "RH2M": np.clip(55 + 25 * monsoon + rng.normal(0, 5, n), 20, 98),
        "WS2M": np.clip(2.2 + 1.0 * monsoon + rng.normal(0, 0.4, n), 0.3, None),
        "ALLSKY_SFC_SW_DWN": np.clip(21 - 5 * monsoon + rng.normal(0, 2, n), 5, 30)}, index=idx)
    d["GWETROOT"] = np.clip(0.35 + pd.Series(rain, index=idx).rolling(30, min_periods=1).mean() / 25,
                            0.1, 0.95)
    # IMD district averages: same weather seen by a different product (gridded, area-averaged)
    d["IMD_rain"] = rain * rng.lognormal(0, 0.3, n)
    d["IMD_tmax"] = d.T2M_MAX + 0.6 + rng.normal(0, 0.7, n)
    d["IMD_tmin"] = d.T2M_MIN - 0.4 + rng.normal(0, 0.7, n)
    return d


def r2_mae(y, yhat):
    y, yhat = np.asarray(y), np.asarray(yhat)
    return {"r2": float(1 - ((y - yhat) ** 2).sum() / ((y - y.mean()) ** 2).sum()),
            "mae": float(np.abs(y - yhat).mean())}


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                    encoding="utf-8")


def make(out, seed=42, quick=False):
    out = Path(out)
    (out / "daily").mkdir(parents=True, exist_ok=True)
    (out / "insights").mkdir(exist_ok=True)
    rng = np.random.default_rng(seed)
    candidates = {"ridge": CANDIDATES["ridge"]} if quick else CANDIDATES
    pts = pd.DataFrame(POINTS, columns=["point_id", "state", "district", "lat", "lon"])

    # ---- A3/A4: daily weather, season features, normals from training years only -------------
    dailies, rows, irows = {}, [], []
    for p in pts.itertuples():
        dailies[p.point_id] = daily = make_daily(rng, p.lat)
        daily.to_parquet(out / "daily" / f"{p.point_id}.parquet")
        imd_daily = daily[list(IMD_COLS)].rename(columns=IMD_COLS)
        for season in SEASONS_USED:
            for Y in range(Y0, Y1 + 1):
                s, e = window(season, Y)
                key = {"point_id": p.point_id, "season": season, "crop_year": Y}
                rows.append({**key, **season_features(daily.loc[s:e], p.lat)})
                irows.append({**key, **imd_features(imd_daily.loc[s:e])})          # as 04b
    sf = pd.DataFrame(rows)
    mu = compute_normals(sf, sf.crop_year <= TRAIN_END)
    sf = departures_df(sf, mu)
    mu.to_parquet(out / "normals.parquet", index=False)
    imd = pd.DataFrame(irows)
    mu_imd = (imd[imd.crop_year <= TRAIN_END].groupby(["point_id", "season"])[IMD_NORM]
              .mean().add_prefix("mu_").reset_index())
    imd = imd_departures(imd, mu_imd)
    mu_imd.to_parquet(out / "imd_normals.parquet", index=False)

    # ---- A1/A5: synthetic yields = trend x exp(weather signal + noise) ------------------------
    edd_norm = sf[sf.crop_year <= TRAIN_END].groupby(["point_id", "season"]).edd30.mean()
    fx = sf.set_index(["point_id", "season", "crop_year"])
    rows = []
    for p in pts.itertuples():
        for crop, (base, seasons) in CROPS.items():
            for season in seasons:
                lvl, growth = base * rng.uniform(0.8, 1.2), rng.uniform(0.008, 0.02)
                s_heat, s_water = rng.uniform(0.004, 0.008), rng.uniform(0.0006, 0.0012)
                area0 = rng.uniform(5e3, 6e4)
                for Y in range(Y0, Y1 + 1):
                    f = fx.loc[(p.point_id, season, Y)]
                    signal = -s_heat * (f.edd30 - edd_norm[(p.point_id, season)]) + s_water * f.wb_anom
                    y = lvl * (1 + growth * (Y - Y0)) * np.exp(np.clip(signal, -0.6, 0.4)
                                                              + rng.normal(0, 0.05))
                    area = area0 * rng.uniform(0.85, 1.15)
                    rows.append({"state": p.state, "district": p.district, "season": season,
                                 "crop": crop, "crop_year": Y, "area_ha": area,
                                 "production_t": area * y, "yield_t_ha": y})
    crops = pd.DataFrame(rows)
    raw = crops.merge(pts[["state", "district", "point_id", "lat"]], on=["state", "district"],
                      how="inner", validate="m:1")
    raw = raw.merge(sf, on=["point_id", "season", "crop_year"], how="inner", validate="m:1")
    raw = raw.merge(imd, on=["point_id", "season", "crop_year"], how="left", validate="m:1")  # as 05
    raw["series_id"] = raw[["state", "district", "crop", "season"]].agg("|".join, axis=1)
    n = len(raw)
    log = {"raw": int(n * 3.1), "in_scope": int(n * 2.6), "tonne_crops": int(n * 2.3),  # synthetic
           "area_prod_present": int(n * 2.0), "area_ge_min": int(n * 1.5),
           "tails_trimmed": int(n * 1.48), "matched_weather": int(n * 1.2),
           "joined_weather": int(n * 1.2), "series_ge_min_years": n,
           "series": int(raw.series_id.nunique()), "districts": int(raw.point_id.nunique()),
           "crops": int(raw.crop.nunique()), "states": int(raw.state.nunique())}
    write_json(out / "filter_log.json", log)

    # ---- A6 Experiment 1, A7 trend, Rabi check, A8 CV selection (as pipeline/06_train.py) -----
    enc = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
    raw[ID_CODES] = enc.fit_transform(raw[ID])
    tr, te = raw[raw.crop_year <= TRAIN_END], raw[raw.crop_year > TRAIN_END]
    smean = tr.groupby("series_id").yield_t_ha.mean()
    te = te[te.series_id.isin(smean.index)]
    exp1 = {"series_mean": r2_mae(te.yield_t_ha, te.series_id.map(smean)), "rows": len(te)}
    for key, feats in {"identity_only": ID_CODES, "identity_weather": ID_CODES + F19}.items():
        m = HistGradientBoostingRegressor(random_state=42,
                                          categorical_features=[f in ID_CODES for f in feats])
        m.fit(tr[feats], tr.yield_t_ha)
        exp1[key] = r2_mae(te.yield_t_ha, m.predict(te[feats]))

    panel = add_trend(raw).dropna(subset=["y_trend"])
    rabi = sf[sf.season == "Rabi"][["point_id", "crop_year", "p_anom", "t_anom"]]
    prev = rabi.assign(crop_year=rabi.crop_year + 1).rename(columns={"p_anom": "p_prev", "t_anom": "t_prev"})
    w = (panel[(panel.crop == "Wheat") & (panel.season == "Rabi")][["point_id", "crop_year", "a"]]
         .merge(rabi, on=["point_id", "crop_year"]).merge(prev, on=["point_id", "crop_year"]))
    rabi_check = {"rows": len(w),
                  "corr_a_t_anom_NovY_MarY1": float(w.a.corr(w.t_anom)),
                  "corr_a_t_anom_NovY-1_MarY": float(w.a.corr(w.t_prev)),
                  "corr_a_p_anom_NovY_MarY1": float(w.a.corr(w.p_anom)),
                  "corr_a_p_anom_NovY-1_MarY": float(w.a.corr(w.p_prev))}

    train = panel[panel.crop_year <= TRAIN_END]
    # the demo uses the released model's feature set (artifacts-v1.2: id+v2+imd+monthly), so every
    # consumer exercises the IMD and monthly-timing paths and every metrics key (e.g. importance.timing)
    # is filled exactly as in the real release
    v3_sets = {k: FEATURE_SETS[k] for k in ("id+v2+imd+monthly",)}
    cv = cv_table(train, candidates=candidates, feature_sets=v3_sets)
    best_name, best_set, best_k = min(cv, key=cv.get)
    # trend-only baseline on the same folds (it predicts a = 0), as pipeline/06_train.py reports it
    from core.model import FOLDS
    cv_base = float(np.mean([train[train.crop_year.isin(v)].a.abs().mean() for _, v in FOLDS]))
    feats, K = FEATURE_SETS[best_set], best_k

    # ---- A9 evaluation (as pipeline/07_evaluate.py) -------------------------------------------
    model, medians = fit(best_name, feats, train, shrink=K)
    test = predict(model, medians, feats, panel[panel.crop_year > TRAIN_END])
    test["y_hat"] = test.y_trend * np.exp(test.a_hat)
    yield_mae_trend = float((test.yield_t_ha - test.y_trend).abs().mean())
    yield_mae_model = float((test.yield_t_ha - test.y_hat).abs().mean())
    headline = {"rows": len(test), "mae_base": float(test.err_base.mean()),
                "mae_model": float(test.err_model.mean()), "skill": skill(test),
                "skill_ci_district": boot_skill(test),
                "r2_anomaly": float(1 - ((test.a - test.a_hat) ** 2).sum()
                                    / ((test.a - test.a.mean()) ** 2).sum()),
                "yield_gain": 1 - yield_mae_model / yield_mae_trend,
                "yield_mae_trend": yield_mae_trend, "yield_mae_model": yield_mae_model}

    def groups_skill(col):
        return [{col: k, "n": len(d), "skill": skill(d), "ci": boot_skill(d)}
                for k, d in test.groupby(col) if len(d) >= MIN_GROUP_ROWS]

    ablation = []
    for set_name, fs in {"identity_only": ID_CODES, "weather_only": FV2,
                         "identity_weather": ID_CODES + FV2}.items():
        m, med = fit(best_name, fs, train, shrink=K)
        d = predict(m, med, fs, test)
        ablation.append({"set": set_name, "mae": float(d.err_model.mean()),
                         "skill": skill(d), "ci": boot_skill(d)})
    importance = grouped_importance(model, test[feats].fillna(medians), test.a)

    # spatial: state-level panel vs district panel subsampled to the same size
    keys = ["state", "crop", "season", "crop_year"]
    agg = raw.groupby(keys)[["area_ha", "production_t"]].sum()
    for c in [f for f in feats if f in raw and f not in ID_CODES]:  # features of the chosen model
        wgt = raw.area_ha.where(raw[c].notna())
        agg[c] = (raw[c] * wgt).groupby([raw[k] for k in keys]).sum() / wgt.groupby([raw[k] for k in keys]).sum()
    sp = agg.reset_index()
    sp["yield_t_ha"] = sp.production_t / sp.area_ha
    sp["district"], sp["point_id"] = "(state)", sp.state
    sp[ID_CODES] = enc.transform(sp[ID])
    sp["series_id"] = sp[["state", "crop", "season"]].agg("|".join, axis=1)
    sp = add_trend(sp).dropna(subset=["y_trend"])
    s_tr, s_te = sp[sp.crop_year <= TRAIN_END], sp[sp.crop_year > TRAIN_END]
    m, med = fit(best_name, feats, s_tr, shrink=K)
    s_te = predict(m, med, feats, s_te)
    sub, srng = [], np.random.default_rng(42)
    for _ in range(10):
        tr_s = train.sample(n=min(len(s_tr), len(train)), random_state=int(srng.integers(1e9)))
        te_s = test.sample(n=min(len(s_te), len(test)), random_state=int(srng.integers(1e9)))
        m2, med2 = fit(best_name, feats, tr_s, shrink=K)
        sub.append(skill(predict(m2, med2, feats, te_s)))
    spatial = {"district": {"rows_train": len(train), "rows_test": len(test),
                            "skill": headline["skill"], "ci": headline["skill_ci_district"]},
               "district_subsampled": {"rows_train": len(s_tr), "rows_test": len(s_te), "repeats": 10,
                                       "skill_mean": float(np.mean(sub)), "skill_min": float(np.min(sub)),
                                       "skill_max": float(np.max(sub))},
               "state": {"rows_train": len(s_tr), "rows_test": len(s_te), "skill": skill(s_te),
                         "ci": boot_skill(s_te, by="state"), "mae": float(s_te.err_model.mean())}}

    # leave-one-year-out: trend and normals refitted without year t
    lo_rows = []
    for t in range(2002, Y1 + 1):
        others = add_trend(raw[raw.crop_year != t])
        held = panel[panel.crop_year == t]
        d = pd.concat([others, held[others.columns]]).dropna(subset=["y_trend"])
        d = departures_df(d, compute_normals(sf, sf.crop_year != t))
        mu_t = (imd[imd.crop_year != t].groupby(["point_id", "season"])[IMD_NORM]
                .mean().add_prefix("mu_").reset_index())
        d = imd_departures(d, mu_t)                          # IMD normals also without year t
        m, med = fit(best_name, feats, d[d.crop_year != t], shrink=K)
        lo_rows.append(predict(m, med, feats, d[d.crop_year == t])
                       [["state", "district", "crop", "season", "crop_year", "point_id",
                         "a", "a_hat", "err_model", "err_base"]])
    lo = pd.concat(lo_rows, ignore_index=True)
    loyo = {"skill": skill(lo), "ci": boot_skill(lo, by="crop_year"),
            "per_year": [{"year": int(y), "n": len(d), "skill": skill(d)} for y, d in lo.groupby("crop_year")]}

    # ---- A10 export (as pipeline/08_export.py) ------------------------------------------------
    bundle = {"model": model, "features": feats, "medians": medians.to_dict(), "encoder": enc,
              "version": DEMO_VERSION}
    joblib.dump(bundle, out / "model.joblib")
    test[["state", "district", "crop", "season", "crop_year", "a", "a_hat", "y_trend",
          "yield_t_ha", "y_hat"]].to_parquet(out / "test_predictions.parquet", index=False)
    lo.to_parquet(out / "loyo_predictions.parquet", index=False)
    panel_ui = panel[["state", "district", "crop", "season", "crop_year", "point_id", "lat", "area_ha",
                      "yield_t_ha", "y_trend", "a"] + ID_CODES + FV2 + FIMD + FMON].reset_index(drop=True)
    panel_ui.to_parquet(out / "panel_ui.parquet", index=False)
    tr_rows = panel[panel.crop_year <= TRAIN_END]
    meta = [{"name": f, "unit": u, "group": g, "description": d,
             "min": float(tr_rows[f].min()), "max": float(tr_rows[f].max())} for f, (u, g, d) in META.items()]
    write_json(out / "feature_meta.json", meta)
    metrics = {"version": DEMO_VERSION, "created": dt.datetime.now().isoformat(timespec="seconds"),
               "is_demo": True, "years": {"start": Y0, "end": Y1, "train_end": TRAIN_END},
               "data": log, "experiment1": exp1,
               "selection": {"model": best_name, "feature_set": best_set, "shrink": K,
                             "cv_mae_baseline": cv_base,
                             "cv_mae": {"|".join(map(str, k)): v for k, v in cv.items()}},
               "test": headline, "ablation": ablation,
               "per_crop": groups_skill("crop"), "per_season": groups_skill("season"),
               "importance": importance, "spatial": spatial, "loyo": loyo, "rabi_check": rabi_check,
               "protocol": {"normals": "computed on training years 1997-train_end, not per CV fold",
                            "cv_fill_and_winsor": "medians and 1/99% winsor limits per CV fold",
                            "ci": "95% cluster bootstrap, 1000 draws (districts; years for LOYO)",
                            "trend": "0.3 x Theil-Sen line + 0.7 x mean of last 3 known years",
                            "shrink": "prediction scale factor chosen by CV on training years",
                            "holdout_history": "demo fixtures: single synthetic hold-out",
                            "imd": "synthetic IMD rain/Tmax/Tmin; normals from training years "
                                   "(refitted without year t in LOYO)",
                            "demo": "SYNTHETIC fixtures from scripts/make_demo_artifacts.py"}}
    write_json(out / "metrics.json", metrics)

    make_insights(out, panel_ui, dailies, mu, mu_imd, bundle, meta, metrics, lo, pts)
    return out


def make_insights(out, panel_ui, dailies, normals, imd_normals, bundle, meta, metrics, lo, pts):
    """Role C's files (guide C1-C5) and Role D's districts.geojson, computed the guide's way."""
    ins = out / "insights"
    feats, med, model = bundle["features"], pd.Series(bundle["medians"]), bundle["model"]

    # C1 scenarios: shift 2011-2020 daily weather (POWER and IMD columns), recompute features
    base = panel_ui[panel_ui.crop_year.between(2011, 2020)]
    rows = []
    for r in base[["point_id", "lat", "season", "crop_year"]].drop_duplicates().itertuples():
        for name, (dt_c, dp) in {"base": (0, 0), **SCEN}.items():
            f = recompute(dailies[r.point_id], r.lat, r.point_id, r.season, r.crop_year,
                          normals, imd_normals, dt_c, dp)
            rows.append({"point_id": r.point_id, "season": r.season, "crop_year": r.crop_year,
                         "scenario": name, **f})
    wx = pd.DataFrame(rows)
    ids = ["state", "district", "crop", "season", "crop_year", "point_id", "area_ha"] + ID_CODES
    d = base[ids].merge(wx, on=["point_id", "season", "crop_year"], how="inner", validate="m:m")
    d["a_hat"] = model.predict(d[feats].fillna(med))
    lim = {m["name"]: (m["min"], m["max"]) for m in meta if m["name"] in feats}
    d["out_of_range"] = np.column_stack([~d[k].between(*v) for k, v in lim.items()]).any(1)
    key = ["state", "district", "crop", "season", "crop_year"]
    a0 = d[d.scenario == "base"].set_index(key).a_hat.rename("a_hat0")
    d = d[d.scenario != "base"].join(a0, on=key)
    d["impact_pct"] = 100 * (np.exp(d.a_hat - d.a_hat0) - 1)
    reliable = {r["crop"] for r in metrics["per_crop"] if r["ci"][0] > 0}
    sc = (d.groupby(["state", "district", "crop", "season", "scenario"])
          .agg(impact_pct=("impact_pct", "mean"), years=("crop_year", "nunique"),
               out_of_range_share=("out_of_range", "mean"), area_ha=("area_ha", "mean"))
          .reset_index())
    sc["reliable"] = sc.crop.isin(reliable)
    sc.to_parquet(ins / "scenarios.parquet", index=False)

    # C2 vulnerability: area-weighted impact under T+2,P-20, reliable crops only
    s = sc[(sc.scenario == "T+2,P-20") & sc.reliable]
    vul = []
    for (st, di), g in s.groupby(["state", "district"]):
        wgt = g.area_ha
        vul.append({"state": st, "district": di,
                    "impact_pct": float((g.impact_pct * wgt).sum() / wgt.sum()),
                    "n_crops": int(g.crop.nunique()), "main_crop": g.loc[wgt.idxmax(), "crop"],
                    "out_of_range_share": float((g.out_of_range_share * wgt).sum() / wgt.sum())})
    v = pd.DataFrame(vul, columns=["state", "district", "impact_pct", "n_crops", "main_crop",
                                   "out_of_range_share"])
    v = v.sort_values("impact_pct").reset_index(drop=True)
    v.insert(0, "rank", v.index + 1)
    v.to_csv(ins / "vulnerability.csv", index=False)

    # C3 response curves: manual partial dependence (same as sklearn kind="average")
    curves = {}
    for crop in panel_ui.crop.value_counts().index:
        X = panel_ui.loc[panel_ui.crop == crop, feats].fillna(med)
        curves[crop] = {}
        for f in [f for f in ["t_max", "edd30", "p_tot", "d_max", "n_heat", "wb"] if f in feats]:
            grid = np.linspace(*X[f].quantile([0.05, 0.95]), 25)
            y = np.array([model.predict(X.assign(**{f: g})).mean() for g in grid])
            curves[crop][f] = {"x": grid.round(3).tolist(),
                               "effect_pct": (100 * (np.exp(y - y.mean()) - 1)).round(2).tolist()}
    write_json(ins / "response_curves.json", curves)

    # C4 drought years (Kharif rows of the LOYO predictions)
    k = lo[lo.season == "Kharif"].copy()
    dr, nm = k[k.crop_year.isin(DROUGHT)], k[~k.crop_year.isin(DROUGHT)]
    short = k[k.a <= -0.223]
    drought = {"years": DROUGHT,
               "skill_drought": skill(dr), "ci_drought": boot_skill(dr, by="crop_year"),
               "skill_normal": skill(nm), "ci_normal": boot_skill(nm, by="crop_year"),
               "shortfall_rows": len(short),
               "shortfall_hit_rate": float((short.a_hat < 0).mean()) if len(short) else None,
               "per_year": [{"year": int(y), "n": len(g), "skill": skill(g), "mean_a": float(g.a.mean())}
                            for y, g in k.groupby("crop_year")],
               "per_crop": [{"crop": c, "n": len(g), "skill": skill(g)}
                            for c, g in dr.groupby("crop") if len(g) >= 5]}
    write_json(ins / "drought.json", drought)

    # C5 insights.json - the one file the API, UI, figures, audit and report read
    r = sc[sc.reliable]
    insights = {"version": "1.0.0", "created": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                "is_demo": True, "model_version": bundle["version"], "baseline_years": [2011, 2020],
                "artifact_release": "demo",
                "scenarios": [{"name": nm_, "temp_delta_c": t, "rain_delta_pct": p,
                               "median_impact_pct": float(r[r.scenario == nm_].impact_pct.median()),
                               "share_out_of_range": float(r[r.scenario == nm_].out_of_range_share.mean())}
                              for nm_, (t, p) in SCEN.items()],
                "top_vulnerable": v.head(10)[["state", "district", "impact_pct", "main_crop"]].to_dict("records"),
                "drought": {k_: drought[k_] for k_ in ("years", "skill_drought", "ci_drought", "skill_normal",
                                                      "ci_normal", "shortfall_hit_rate")},
                "curves": {"crops": list(curves), "features": sorted({f for c in curves.values() for f in c})}}
    write_json(ins / "insights.json", insights)

    # D4 districts.geojson: 3 square "districts" around the demo centroids (not real boundaries)
    t = pd.read_parquet(out / "test_predictions.parquet")
    t["eb"], t["em"] = t.a.abs(), (t.a - t.a_hat).abs()
    sk = {k_: float(1 - g.em.sum() / g.eb.sum()) for k_, g in t.groupby(["state", "district"])}
    vi = v.set_index(["state", "district"])
    feats_geo = []
    for p in pts.itertuples():
        h = 0.12
        ring = [[p.lon - h, p.lat - h], [p.lon + h, p.lat - h], [p.lon + h, p.lat + h],
                [p.lon - h, p.lat + h], [p.lon - h, p.lat - h]]
        hit = (p.state, p.district) in vi.index
        feats_geo.append({"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [ring]},
                          "properties": {"state": p.state, "district": p.district, "point_id": p.point_id,
                                         "impact_pct": float(vi.loc[(p.state, p.district), "impact_pct"]) if hit else None,
                                         "rank": int(vi.loc[(p.state, p.district), "rank"]) if hit else None,
                                         "skill": sk.get((p.state, p.district))}})
    write_json(ins / "districts.geojson", {"type": "FeatureCollection", "is_demo": True, "features": feats_geo})


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    target = Path(args[0]) if args else ROOT / "artifacts_demo"
    make(target, quick="--quick" in sys.argv)
    print(f"demo artefacts written to {target}  (is_demo = true; placeholders only)")
