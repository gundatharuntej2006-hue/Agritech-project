# pipeline/08_export.py -- A10: write the contract artefacts in artifacts/
import datetime as dt
import json
import sys
from pathlib import Path

import joblib
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.model import FIMD, FMON, FV2, ID_CODES
from core.power import load_daily

cfg = yaml.safe_load(open("config/config.yaml"))
TE = cfg["years"]["train_end"]
ART = Path("artifacts"); (ART / "daily").mkdir(parents=True, exist_ok=True)
st = joblib.load("data/processed/train_state.joblib")
ev = joblib.load("data/processed/eval_state.joblib")
import pandas as pd  # noqa: E402
panel = pd.read_parquet("data/processed/panel_model.parquet")
test, h = ev["test"], ev["headline"]

joblib.dump({"model": ev["model"], "features": ev["feats"], "medians": ev["medians"].to_dict(),
             "encoder": st["enc"], "version": "3.0.0"}, ART / "model.joblib")
test[["state", "district", "crop", "season", "crop_year", "a", "a_hat", "y_trend",
      "yield_t_ha", "y_hat"]].to_parquet(ART / "test_predictions.parquet", index=False)
ev["loyo_rows"].to_parquet(ART / "loyo_predictions.parquet", index=False)  # for Role C drought analysis
panel_ui_cols = ["state", "district", "crop", "season", "crop_year", "point_id", "lat",
                 "area_ha", "yield_t_ha", "y_trend", "a"] + ID_CODES + FV2 + FIMD + FMON
panel[panel_ui_cols].to_parquet(ART / "panel_ui.parquet", index=False)
for pid in panel.point_id.unique():  # daily weather for the what-if simulator: POWER + IMD columns
    imd_d = pd.read_parquet(f"data/interim/imd_daily/{pid}.parquet").add_prefix("IMD_")
    load_daily(pid).join(imd_d, how="left").to_parquet(ART / "daily" / f"{pid}.parquet")

META = {  # name: (unit, group, description)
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
tr = panel[panel.crop_year <= TE]
meta = [{"name": f, "unit": u, "group": g, "description": d,
         "min": float(tr[f].min()), "max": float(tr[f].max())} for f, (u, g, d) in META.items()]
json.dump(meta, open(ART / "feature_meta.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)

metrics = {"version": "3.0.0", "created": dt.datetime.now().isoformat(), "is_demo": False,
           "years": cfg["years"], "data": json.load(open(ART / "filter_log.json")),
           "experiment1": st["experiment1"],
           "selection": {"model": st["best_name"], "feature_set": st["best_set"], "shrink": st["best_k"],
                         "cv_mae_baseline": st["base_cv"],
                         "cv_mae": {"|".join(map(str, k)): v for k, v in st["cv"].items()}},
           "test": {k: h[k] for k in ["rows", "mae_base", "mae_model", "skill",
                                      "skill_ci_district", "r2_anomaly", "yield_gain",
                                      "yield_mae_trend", "yield_mae_model"]},
           "ablation": ev["ablation"], "per_crop": ev["per_crop"], "per_season": ev["per_season"],
           "importance": ev["importance"], "spatial": ev["spatial"], "loyo": ev["loyo"],
           "rabi_check": st["rabi_check"],
           "protocol": {"normals": "computed on training years 1997-train_end, not per CV fold",
                        "cv_fill_and_winsor": "medians and 1/99% winsor limits per CV fold",
                        "ci": "95% cluster bootstrap, 1000 draws (districts; years for LOYO)",
                        "trend": "0.3 x Theil-Sen line + 0.7 x mean of last 3 known years (chosen on 2007-2015)",
                        "shrink": "prediction scale factor chosen by CV on training years",
                        "holdout_history": "v1 (Theil-Sen trend, no shrink) and v2 (+ blended trend, CV shrink) were each evaluated on 2016-2020 once; v3 adds IMD gridded rain/temperature and monthly timing features. Every change was chosen on <=2015 data only; all three results are reported (artifacts/v1, v2)",
                        "imd": "IMD 0.25 deg rain and 1 deg Tmax/Tmin averaged over district polygons; normals from training years (refitted without year t in LOYO)"}}
json.dump(metrics, open(ART / "metrics.json", "w", encoding="utf-8"), indent=2, default=float, ensure_ascii=False)
print(f"artefacts written: {len(panel)} panel rows, {panel.point_id.nunique()} daily files")
