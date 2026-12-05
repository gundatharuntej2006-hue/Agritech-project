import json
from importlib import import_module

import joblib
import numpy as np
import pandas as pd

from insights.common import write_json


curves = import_module("insights.03_response_curves")


class CropResponseModel:
    def predict(self, rows):
        assert rows.columns.tolist() == ["crop_code", "t_max", "p_tot"]
        assert rows["p_tot"].notna().all()
        return rows["crop_code"] + 0.01 * rows["t_max"] + 0.001 * rows["p_tot"]


def test_response_curves_use_the_crop_grid_and_keep_other_features(tmp_path):
    panel = pd.DataFrame({
        "crop": ["Wheat"] * 3 + ["Rice"] * 2 + ["Maize"] * 4,
        "crop_code": [2, 2, 2, 1, 1, 3, 3, 3, 3],
        "t_max": [20, 25, 30, 35, 45, 20, 21, 22, 23],
        "p_tot": [10, np.nan, 10, 10, 10, 20, 20, 20, 20],
    })
    panel.to_parquet(tmp_path / "panel_ui.parquet", index=False)
    joblib.dump({
        "model": CropResponseModel(),
        "features": ["crop_code", "t_max", "p_tot"],
        "medians": {"p_tot": 10},
    }, tmp_path / "model.joblib")
    write_json(tmp_path / "metrics.json", {"per_crop": [
        {"crop": "Wheat", "ci": [0.01, 0.2]}, {"crop": "Rice", "ci": [0.02, 0.2]},
        {"crop": "Maize", "ci": [-0.01, 0.2]},
    ]})
    output = curves.run(tmp_path)
    result = json.loads(output.read_text(encoding="utf-8"))

    assert list(result) == ["Wheat", "Rice"]
    assert list(result["Wheat"]) == ["t_max", "p_tot"]
    wheat = result["Wheat"]["t_max"]
    grid = np.linspace(20.5, 29.5, 25)
    assert wheat["x"] == grid.round(3).tolist()
    assert wheat["effect_pct"] == (100 * np.expm1((grid - 25) / 100)).round(2).tolist()
    assert result["Rice"]["t_max"]["x"][0] == 35.5
    assert result["Wheat"]["p_tot"]["effect_pct"] == [0.0] * 25
