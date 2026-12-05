# tests/insights/test_insights.py  (run after insights/01-05 on demo or real artefacts)
import json
from pathlib import Path
import numpy as np, pandas as pd, pytest
from core.seasons import window
from core.features import season_features, departures_df

ART = Path("artifacts"); INS = ART / "insights"
pytestmark = pytest.mark.skipif(not (INS / "insights.json").exists(), reason="insights not built")


def test_base_features_equal_panel():
    p = pd.read_parquet(ART / "panel_ui.parquet").iloc[0]
    daily = pd.read_parquet(ART / "daily" / f"{p.point_id}.parquet")
    f = season_features(daily.loc[slice(*window(p.season, p.crop_year))], p.lat)
    f = departures_df(pd.DataFrame([{"point_id": p.point_id, "season": p.season, **f}]),
                      pd.read_parquet(ART / "normals.parquet")).iloc[0]
    for k in ("t_mean", "p_tot", "gdd", "edd30", "p_anom", "t_anom"):
        assert np.isclose(f[k], p[k], equal_nan=True), k


def test_impacts_finite():
    assert np.isfinite(pd.read_parquet(INS / "scenarios.parquet").impact_pct).all()


def test_files_agree():
    ins = json.load(open(INS / "insights.json", encoding="utf-8"))
    v = pd.read_csv(INS / "vulnerability.csv")
    assert [d["district"] for d in ins["top_vulnerable"]] == v.district.head(len(ins["top_vulnerable"])).tolist()
    names = set(pd.read_parquet(INS / "scenarios.parquet").scenario)
    assert {s["name"] for s in ins["scenarios"]} <= names

# Zero scenario: add ("zero", (0, 0)) to SCEN in 01_scenarios.py once and assert impact_pct == 0.
