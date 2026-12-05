import json
import sys
from importlib import import_module
from types import ModuleType

import joblib
import numpy as np
import pandas as pd
import pytest

from insights.common import ARTIFACTS, BASELINE_YEARS, SCENARIOS


scenarios = import_module("insights.01_scenarios")


class WeatherModel:
    def predict(self, features):
        return features["rain_departure"] / 100 - features["temperature"] / 100


def test_scenarios_from_parquet(tmp_path, monkeypatch):
    observations = []

    def window(season, year):
        assert season == "Kharif"
        return f"{year}-07-01", f"{year}-07-02"

    def season_features(daily, latitude):
        observations.append((daily["T2M_MIN"].mean(), daily["T2M_MAX"].mean()))
        assert latitude == 15.0
        return {
            "temperature": daily["T2M"].mean(),
            "rain": daily["PRECTOTCORR"].sum(),
        }

    def departures_df(weather, normals):
        weather = weather.merge(normals, on=["point_id", "season"], validate="m:1")
        return weather.assign(rain_departure=weather["rain"] - weather["normal_rain"])

    core = ModuleType("core")
    feature_module = ModuleType("core.features")
    feature_module.departures_df = departures_df
    feature_module.season_features = season_features
    season_module = ModuleType("core.seasons")
    season_module.window = window
    monkeypatch.setitem(sys.modules, "core", core)
    monkeypatch.setitem(sys.modules, "core.features", feature_module)
    monkeypatch.setitem(sys.modules, "core.seasons", season_module)

    panel = pd.DataFrame([
        ("Rice", 2010, 1000),
        ("Rice", 2011, 100),
        ("Rice", 2020, 300),
        ("Maize", 2020, 200),
    ], columns=["crop", "crop_year", "area_ha"]).assign(
        state="Karnataka", district="Example", season="Kharif", point_id="p", lat=15.0
    )
    panel.to_parquet(tmp_path / "panel_ui.parquet", index=False)
    pd.DataFrame({
        "point_id": ["p"], "season": ["Kharif"], "normal_rain": [20.0]
    }).to_parquet(tmp_path / "normals.parquet", index=False)
    (tmp_path / "daily").mkdir()
    pd.DataFrame({
        "T2M": [19, 21, 19, 21],
        "T2M_MIN": [14, 16, 14, 16],
        "T2M_MAX": [24, 26, 24, 26],
        "PRECTOTCORR": [10, 10, 10, 10],
    }, index=pd.to_datetime([
        "2011-07-01", "2011-07-02", "2020-07-01", "2020-07-02",
    ])).to_parquet(tmp_path / "daily" / "p.parquet")
    joblib.dump({
        "model": WeatherModel(), "features": ["temperature", "rain_departure"], "medians": {}
    }, tmp_path / "model.joblib")
    (tmp_path / "feature_meta.json").write_text(json.dumps({
        "temperature": {"min": 10, "max": 21}, "rain_departure": {"min": -10, "max": 10},
    }), encoding="utf-8")
    (tmp_path / "metrics.json").write_text(json.dumps({"per_crop": [
        {"crop": "Rice", "ci": [0.01, 0.2]}, {"crop": "Maize", "ci": [None, None]},
    ]}), encoding="utf-8")

    output = scenarios.run(tmp_path, scenarios={**SCENARIOS, "zero": (0, 0)})
    impacts = pd.read_parquet(output).set_index(["crop", "scenario"])
    assert set(impacts.index.get_level_values("scenario")) == {*SCENARIOS, "zero"}
    assert len(observations) == 2 * (len(SCENARIOS) + 2)
    assert (17.0, 27.0) in observations
    assert np.isfinite(impacts["impact_pct"]).all()
    assert (impacts.xs("zero", level="scenario")["impact_pct"] == 0.0).all()
    rice = impacts.loc[("Rice", "T+2,P-20")]
    assert rice["impact_pct"] == pytest.approx(100 * np.expm1(-0.06))
    assert rice["years"] == 2
    assert rice["area_ha"] == 200
    assert rice["out_of_range_share"] == 1
    assert rice["reliable"]
    assert not impacts.loc[("Maize", "T+1"), "reliable"]
    assert impacts.loc[("Rice", "T+1"), "out_of_range_share"] == 0


def test_recomputed_baseline_features_match_training_panel():
    if not (ARTIFACTS / "panel_ui.parquet").is_file():
        pytest.skip("Role A's panel artefact is unavailable")

    from core.features import departures_df, season_features
    from core.seasons import window

    panel = pd.read_parquet(ARTIFACTS / "panel_ui.parquet")
    observed = panel.loc[panel["crop_year"].between(*BASELINE_YEARS)].iloc[:1]
    weather = scenarios.seasonal_weather(
        observed,
        lambda point_id: pd.read_parquet(ARTIFACTS / "daily" / f"{point_id}.parquet"),
        window,
        season_features,
        {"base": (0, 0)},
    )
    recomputed = departures_df(weather, pd.read_parquet(ARTIFACTS / "normals.parquet"))
    for name in ("t_mean", "p_tot", "gdd", "edd30", "p_anom", "t_anom"):
        assert np.isclose(recomputed[name].iloc[0], observed[name].iloc[0], equal_nan=True), name
