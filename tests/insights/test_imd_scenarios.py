from importlib import import_module

import joblib
import numpy as np
import pandas as pd
import pytest

from insights.common import SCENARIOS, write_json


scenarios = import_module("insights.01_scenarios")
MODEL_FEATURES = ["imd_p_m1_anom", "imd_tx_m1_anom", "imd_p_m5_anom", "p_tot", "t_max"]


class TimingModel:
    def predict(self, rows):
        return (
            rows["imd_p_m1_anom"] + rows["imd_tx_m1_anom"] / 10
            + rows["imd_p_m5_anom"] + rows["p_tot"] / 1000 + rows["t_max"] / 100
        )


def test_imd_scenarios_against_shared_training_features(tmp_path):
    features = pytest.importorskip("core.features")
    if not hasattr(features, "imd_departures"):
        pytest.skip("Role A's IMD feature functions are unavailable")

    panel = pd.DataFrame([{
        "state": "Karnataka", "district": "Example", "crop": "Rice", "season": "Summer",
        "point_id": 1, "lat": 15.0, "crop_year": 2014, "area_ha": 100.0,
    }])
    dates = pd.date_range("2014-03-01", "2014-06-30", freq="D")
    daily = pd.DataFrame({
        "T2M": 25.0, "T2M_MAX": 30.0, "T2M_MIN": 20.0, "PRECTOTCORR": 5.0,
        "RH2M": 60.0, "WS2M": 2.0, "ALLSKY_SFC_SW_DWN": 20.0, "GWETROOT": 0.5,
        "IMD_rain": 10.0, "IMD_tmax": 32.0, "IMD_tmin": 22.0,
    }, index=dates)
    (tmp_path / "daily").mkdir()
    daily_path = tmp_path / "daily" / "1.parquet"
    daily.to_parquet(daily_path)

    point_season = {"point_id": 1, "season": "Summer"}
    nasa_training = pd.DataFrame([{**point_season, **features.season_features(daily, 15.0)}])
    features.compute_normals(nasa_training, np.array([True])).to_parquet(
        tmp_path / "normals.parquet", index=False
    )
    imd_training = features.imd_features(daily[["IMD_rain", "IMD_tmax", "IMD_tmin"]].rename(
        columns={"IMD_rain": "rain", "IMD_tmax": "tmax", "IMD_tmin": "tmin"}
    ))
    pd.DataFrame([{
        **point_season, **{f"mu_{name}": imd_training[name] for name in features.IMD_NORM}
    }]).to_parquet(tmp_path / "imd_normals.parquet", index=False)

    panel.to_parquet(tmp_path / "panel_ui.parquet", index=False)
    joblib.dump({
        "model": TimingModel(), "features": MODEL_FEATURES, "medians": {"imd_p_m5_anom": 0.0},
    }, tmp_path / "model.joblib")
    write_json(tmp_path / "feature_meta.json", [
        {"name": "imd_tx_m1_anom", "min": -1, "max": 1},
        {"name": "imd_p_m1_anom", "min": -1, "max": 1},
        {"name": "imd_p_m5_anom", "min": -1, "max": 1},
    ])
    write_json(tmp_path / "metrics.json", {"per_crop": [{"crop": "Rice", "ci": [0.01, 0.2]}]})

    combined = "T+2,P-20"
    weather = scenarios.recompute_weather(
        tmp_path, panel, MODEL_FEATURES, {"base": (0, 0), combined: (2, -20)}
    ).set_index("scenario")
    assert weather.loc["base", "imd_edd30"] == pytest.approx(imd_training["imd_edd30"])
    assert weather.loc["base", "imd_p_tot"] == pytest.approx(imd_training["imd_p_tot"])
    assert weather.loc[combined, "imd_tmin"] == pytest.approx(24)
    assert weather.loc[combined, "imd_p_tot"] == pytest.approx(976)
    assert weather.loc[combined, "imd_p_m1_anom"] == pytest.approx((248 - 310) / 320)
    assert weather.loc[combined, "imd_tx_m1_anom"] == pytest.approx(2)
    assert pd.isna(weather.loc[combined, "imd_p_m5_anom"])

    output = scenarios.run(tmp_path, scenarios={**SCENARIOS, "zero": (0, 0)})
    impacts = pd.read_parquet(output).set_index("scenario")
    expected_delta = (248 - 310) / 320 + 2 / 10 + (488 - 610) / 1000 + 2 / 100
    assert impacts.loc[combined, "impact_pct"] == pytest.approx(100 * np.expm1(expected_delta))
    assert impacts.loc[combined, "out_of_range_share"] == 1
    assert impacts.loc["zero", "impact_pct"] == 0
    assert impacts.loc["zero", "out_of_range_share"] == 0

    daily.drop(columns="IMD_rain").to_parquet(daily_path)
    with pytest.raises(ValueError, match="missing IMD columns.*IMD_rain"):
        scenarios.run(tmp_path)
