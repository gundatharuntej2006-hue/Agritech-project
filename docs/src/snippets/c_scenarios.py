# insights/01_scenarios.py -- yield impact of uniform warming / rainfall change, 2011-2020 weather
import json, sys
from pathlib import Path
import joblib, numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.seasons import window
from core.features import season_features, departures_df, imd_features, imd_departures

ART = Path("artifacts"); OUT = ART / "insights"; OUT.mkdir(exist_ok=True)
SCEN = {"base": (0, 0), "T+1": (1, 0), "T+2": (2, 0), "P-20": (0, -20), "P+20": (0, 20), "T+2,P-20": (2, -20)}
YEARS = range(2011, 2021)

b = joblib.load(ART / "model.joblib"); feats = b["features"]; med = pd.Series(b["medians"])
panel = pd.read_parquet(ART / "panel_ui.parquet")
panel = panel[panel.crop_year.isin(YEARS)]
normals = pd.read_parquet(ART / "normals.parquet")
imd_normals = pd.read_parquet(ART / "imd_normals.parquet")
meta = json.load(open(ART / "feature_meta.json", encoding="utf-8"))
m = json.load(open(ART / "metrics.json", encoding="utf-8"))
reliable = {r["crop"] for r in m["per_crop"] if r["ci"][0] > 0}

# weather features depend only on (point, season, year): compute once per scenario
keys = panel[["point_id", "lat", "season", "crop_year"]].drop_duplicates()
rows = []
for pid, g in keys.groupby("point_id"):
    daily = pd.read_parquet(ART / "daily" / f"{pid}.parquet")
    for r in g.itertuples():
        s, e = window(r.season, r.crop_year)
        w0 = daily.loc[s:e]
        for name, (dt, dp) in SCEN.items():
            w = w0.copy()
            w[["T2M", "T2M_MAX", "T2M_MIN", "IMD_tmax", "IMD_tmin"]] += dt   # shift NASA and IMD alike
            w[["PRECTOTCORR", "IMD_rain"]] *= 1 + dp / 100
            imd_w = w[["IMD_rain", "IMD_tmax", "IMD_tmin"]].rename(columns=lambda c: c[4:].lower())
            rows.append({"point_id": pid, "season": r.season, "crop_year": r.crop_year,
                         "scenario": name, **season_features(w, r.lat), **imd_features(imd_w)})
wx = departures_df(pd.DataFrame(rows), normals)   # same normals and formulas as training
wx = imd_departures(wx, imd_normals)

ids = ["state", "district", "crop", "season", "crop_year", "point_id", "area_ha"] + \
      [c for c in panel if c.endswith("_code")]
d = panel[ids].merge(wx, on=["point_id", "season", "crop_year"], how="inner", validate="m:m")
d["a_hat"] = b["model"].predict(d[feats].fillna(med))
lim = {k: (meta[k]["min"], meta[k]["max"]) for k in feats if k in meta}
d["out_of_range"] = np.column_stack([~d[k].between(*v) for k, v in lim.items()]).any(1)

key = ["state", "district", "crop", "season", "crop_year"]
base = d[d.scenario == "base"].set_index(key).a_hat
d = d[d.scenario != "base"].join(base.rename("a_hat0"), on=key)
d["impact_pct"] = 100 * (np.exp(d.a_hat - d.a_hat0) - 1)
out = (d.groupby(["state", "district", "crop", "season", "scenario"])
        .agg(impact_pct=("impact_pct", "mean"), years=("crop_year", "nunique"),
             out_of_range_share=("out_of_range", "mean"), area_ha=("area_ha", "mean"))
        .reset_index())
out["reliable"] = out.crop.isin(reliable)
out.to_parquet(OUT / "scenarios.parquet", index=False)
print(out.groupby("scenario")[["impact_pct", "out_of_range_share"]].median())
