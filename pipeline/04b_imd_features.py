# pipeline/04b_imd_features.py -- A4b: season and monthly features from IMD district averages
import sys
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.features import IMD_NORM, imd_departures, imd_features
from core.seasons import SEASONS, window

cfg = yaml.safe_load(open("config/config.yaml"))
Y0, Y1, TRAIN_END = cfg["years"]["start"], cfg["years"]["end"], cfg["years"]["train_end"]
IMD = Path("data/interim/imd_daily")

rows = []
for f in sorted(IMD.glob("*.parquet")):
    pid, daily = int(f.stem), pd.read_parquet(f)
    for season in SEASONS:
        for Y in range(Y0, Y1 + 1):
            s, e = window(season, Y)
            rows.append({"point_id": pid, "season": season, "crop_year": Y, **imd_features(daily.loc[s:e])})
feats = pd.DataFrame(rows)

# IMD normals from TRAINING years only
mu = (feats[feats.crop_year <= TRAIN_END].groupby(["point_id", "season"])[IMD_NORM]
      .mean().add_prefix("mu_").reset_index())
feats = imd_departures(feats, mu)
Path("data/processed").mkdir(parents=True, exist_ok=True)  # git-ignored: absent on a fresh clone
feats.to_parquet("data/processed/imd_features.parquet", index=False)
mu.to_parquet("artifacts/imd_normals.parquet", index=False)
print(f"{len(feats)} IMD feature rows, {feats.point_id.nunique()} districts")
