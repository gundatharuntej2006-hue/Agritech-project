# Agritech-project

Machine Learning-Based Weather Impact Analysis for Agriculture (BAIP508 EVS project, BMSIT&M, batch 5A/A10).

Build guides for all four roles: `docs/` (complete guide + Role A, B, C, D).

## Branch `atul`: Role A - data pipeline and model

| Folder | Contents |
|---|---|
| `config/` | `config.yaml` (all thresholds), `district_aliases.csv` (hand-reviewed district renames) |
| `core/` | Shared code for all roles: seasons, weather features (NASA POWER + IMD), trend, model helpers |
| `pipeline/` | Steps 01-08: crops, district matching, weather downloads, features, panel, training, evaluation, export |
| `tests/core/` | Unit and leakage tests (`py -m pytest`) |
| `data/interim/district_map.parquet` | District -> point_id, lat, lon (for map and joins) |
| `artifacts/*.json` | metrics, filter log, feature metadata; `v1/`, `v2/` = earlier model versions for the report |

### Setup

```
py -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Use exactly the pinned scikit-learn version, otherwise `model.joblib` may not load.

### Artefacts (model, panel, daily weather)

`artifacts/` (~210 MB) is not in git. Download the `artifacts-v1` zip from the shared Drive folder and unzip it into the repository root.
The git tag `artifacts-v1` marks the exact code that produced it.

### Re-run the pipeline from raw data

```
py pipeline/01_load_crops.py
py pipeline/02_geo_match.py
py pipeline/03_fetch_power.py        # NASA POWER, ~45 min
py pipeline/03b_imd_district.py      # needs IMD grids in data/raw/imd_rain, data/raw/imd_temp
py pipeline/04_season_features.py
py pipeline/04b_imd_features.py
py pipeline/05_build_panel.py
py pipeline/06_train.py
py pipeline/07_evaluate.py           # includes leave-one-year-out, ~40 min
py pipeline/08_export.py
```

Data sources: DES APY crop statistics (India Data Portal), NASA POWER daily API, IMD gridded rainfall (0.25 deg) and temperature (1 deg), GADM 4.1.
