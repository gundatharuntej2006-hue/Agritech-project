# pipeline/04_season_features.py  -- A4: season features + training-era normals
import sys
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.features import compute_normals, departures_df, season_features
from core.power import load_daily
from core.seasons import SEASONS, window

cfg = yaml.safe_load(open("config/config.yaml"))
Y0, Y1, TRAIN_END = cfg["years"]["start"], cfg["years"]["end"], cfg["years"]["train_end"]

rows = []
for pt in pd.read_parquet("data/interim/district_map.parquet").drop_duplicates("point_id").itertuples():
    daily = load_daily(pt.point_id)
    for season in SEASONS:
        for Y in range(Y0, Y1 + 1):
            s, e = window(season, Y)
            f = season_features(daily.loc[s:e], pt.lat)
            rows.append({"point_id": pt.point_id, "season": season, "crop_year": Y, **f})
feats = pd.DataFrame(rows)

# Climate normals from TRAINING years only (no test leakage)
mu = compute_normals(feats, feats.crop_year <= TRAIN_END)
feats = departures_df(feats, mu)

Path("artifacts").mkdir(exist_ok=True)
Path("data/processed").mkdir(parents=True, exist_ok=True)  # git-ignored: absent on a fresh clone
feats.to_parquet("data/processed/season_features.parquet", index=False)
mu.to_parquet("artifacts/normals.parquet", index=False)  # needed by the simulator
print(f"{len(feats)} season-feature rows, {feats.point_id.nunique()} points")
