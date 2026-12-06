# pipeline/05_build_panel.py  -- A5: join crops + weather, 10-year series filter
import json

import pandas as pd
import yaml

cfg = yaml.safe_load(open("config/config.yaml"))
crops = pd.read_parquet("data/interim/crops_clean.parquet")
dmap = pd.read_parquet("data/interim/district_map.parquet")
feats = pd.read_parquet("data/processed/season_features.parquet")
log = json.load(open("data/interim/filter_log_crops.json"))

panel = crops.merge(dmap[["state", "district", "point_id", "lat"]],
                    on=["state", "district"], how="inner", validate="m:1")
log["matched_weather"] = len(panel)
panel = panel.merge(feats, on=["point_id", "season", "crop_year"],
                    how="inner", validate="m:1")  # Check 4: m:1 cardinality
log["joined_weather"] = len(panel)
imd = pd.read_parquet("data/processed/imd_features.parquet")   # IMD district averages (A4b)
panel = panel.merge(imd, on=["point_id", "season", "crop_year"], how="left", validate="m:1")
print("rows with IMD features:", int(panel.imd_p_tot.notna().sum()), "of", len(panel))
panel["series_id"] = panel[["state", "district", "crop", "season"]].agg("|".join, axis=1)
n_years = panel.groupby("series_id").crop_year.transform("nunique")
panel = panel[n_years >= cfg["filters"]["min_series_years"]]
log["series_ge_min_years"] = len(panel)
log.update(series=int(panel.series_id.nunique()), districts=int(panel.point_id.nunique()),
           crops=int(panel.crop.nunique()), states=int(panel.state.nunique()))

panel.to_parquet("data/processed/panel.parquet", index=False)
json.dump(log, open("artifacts/filter_log.json", "w", encoding="utf-8"), indent=2)
print(json.dumps(log, indent=2))
