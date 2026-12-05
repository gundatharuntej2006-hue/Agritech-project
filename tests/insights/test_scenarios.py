import json
import sys
from importlib import import_module
from types import ModuleType

import joblib
import numpy as np
import pandas as pd
import pytest

from insights.common import ARTIFACTS, BASELINE_YEARS, SCENARIOS, read_json


scenarios = import_module("insights.01_scenarios")


class WeatherModel:
    def predict(self, features):
        return features["rain_departure"] / 100 - features["t_max"] / 100


@pytest.fixture
def scenario_inputs(tmp_path, monkeypatch):
    observations = []

    def window(season, year):
        assert season == "Kharif"
        return f"{year}-07-01", f"{year}-07-02"

    def season_features(daily, latitude):
        observations.append((daily["T2M_MIN"].mean(), daily["T2M_MAX"].mean()))
        assert latitude == 15.0
        return {
            "t_max": daily["T2M"].mean(),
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
        state="Karnataka", district="Example", season="Kharif", point_id="p", lat=15.0,
        t_max=20.0, rain_departure=0.0,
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
        "model": WeatherModel(), "features": ["t_max", "rain_departure"], "medians": {},
        "version": "synthetic-model",
    }, tmp_path / "model.joblib")
    (tmp_path / "feature_meta.json").write_text(json.dumps({
        "t_max": {"min": 10, "max": 21}, "rain_departure": {"min": -10, "max": 10},
    }), encoding="utf-8")
    (tmp_path / "metrics.json").write_text(json.dumps({"is_demo": True, "per_crop": [
        {"crop": "Rice", "ci": [0.01, 0.2]}, {"crop": "Maize", "ci": [None, None]},
    ]}), encoding="utf-8")
    return observations


@pytest.mark.parametrize("metadata_format", ["mapping", "exported_list"])
def test_scenarios_from_parquet(tmp_path, scenario_inputs, metadata_format):
    if metadata_format == "exported_list":
        metadata_path = tmp_path / "feature_meta.json"
        metadata = read_json(metadata_path)
        metadata_path.write_text(json.dumps([
            {"name": name, "unit": "test", "group": "weather", "description": name, **bounds}
            for name, bounds in metadata.items()
        ]), encoding="utf-8")

    output = scenarios.run(tmp_path, scenarios={**SCENARIOS, "zero": (0, 0)})
    impacts = pd.read_parquet(output).set_index(["crop", "scenario"])
    assert set(impacts.index.get_level_values("scenario")) == {*SCENARIOS, "zero"}
    assert len(scenario_inputs) == 2 * (len(SCENARIOS) + 2)
    assert (17.0, 27.0) in scenario_inputs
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


def test_five_scripts_exchange_compatible_artefacts(tmp_path, scenario_inputs, monkeypatch):
    model = ModuleType("core.model")
    model.skill = lambda rows: 1 - rows["err_model"].mean() / rows["err_base"].mean()
    model.boot_skill = lambda rows, by: [0.25, 0.75]
    monkeypatch.setitem(sys.modules, "core.model", model)
    pd.DataFrame({
        "crop_year": [2002, 2009, 2010, 2011],
        "season": ["Kharif"] * 4,
        "crop": ["Rice"] * 4,
        "a": [-0.4, -0.4, -0.1, -0.1],
        "a_hat": [-0.2, -0.2, -0.05, -0.05],
        "err_model": [0.2, 0.2, 0.05, 0.05],
        "err_base": [0.4, 0.4, 0.1, 0.1],
    }).to_parquet(tmp_path / "loyo_predictions.parquet", index=False)

    for module in (
        scenarios,
        import_module("insights.02_vulnerability"),
        import_module("insights.03_response_curves"),
        import_module("insights.04_drought"),
        import_module("insights.05_summary"),
    ):
        output = module.run(tmp_path)
        assert output.is_file()

    result = read_json(output)
    assert result["model_version"] == "synthetic-model"
    assert result["is_demo"] is True
    assert result["top_vulnerable"][0]["main_crop"] == "Rice"
    assert result["drought"]["skill_drought"] == pytest.approx(0.5)
    assert result["drought"]["shortfall_hit_rate"] == 1.0
    assert result["curves"] == {"crops": ["Rice", "Maize"], "features": ["t_max"]}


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
