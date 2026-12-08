import json
import sys
from importlib import import_module
from math import log
from types import ModuleType

import pandas as pd
import pytest

from insights.common import ARTIFACTS


drought = import_module("insights.04_drought")


def test_drought_uses_kharif_loyo_and_bootstraps_by_year(tmp_path, monkeypatch):
    rows = [
        ("Kharif", 2002, "Rice", log(0.8), -0.1, 0.2, 0.4),
        ("Kharif", 2009, "Rice", -0.3, 0.2, 0.2, 0.4),
        ("Kharif", 2014, "Rice", -0.1, 0.1, 0.2, 0.4),
        ("Kharif", 2015, "Rice", -0.1, 0.1, 0.2, 0.4),
        ("Kharif", 2012, "Wheat", -0.223, -0.01, 0.3, 0.4),
        ("Kharif", 2012, "Wheat", -0.2229, -0.01, 0.3, 0.4),
        ("Kharif", 2020, "Wheat", -0.5, -0.01, 0.3, 0.4),
        ("Rabi", 2009, "Wheat", -0.9, -0.4, 0.4, 0.4),
        ("Kharif", 2001, "Rice", -0.9, -0.4, 0.4, 0.4),
    ] + [("Kharif", 2014, "Rice", -0.1, 0.1, 0.2, 0.4)] * 96
    predictions = pd.DataFrame(rows, columns=[
        "season", "crop_year", "crop", "a", "a_hat", "err_model", "err_base",
    ])
    predictions.to_parquet(tmp_path / "loyo_predictions.parquet", index=False)

    def skill(rows):
        return 1 - rows["err_model"].mean() / rows["err_base"].mean()

    calls = []

    def boot_skill(rows, *, by):
        calls.append((by, set(rows[by])))
        return (0.05, 0.65)

    model = ModuleType("core.model")
    model.skill, model.boot_skill = skill, boot_skill
    monkeypatch.setitem(sys.modules, "core", ModuleType("core"))
    monkeypatch.setitem(sys.modules, "core.model", model)
    output = drought.run(tmp_path)
    result = json.loads(output.read_text(encoding="utf-8"))
    assert calls == [("crop_year", {2002, 2009, 2014, 2015}), ("crop_year", {2012, 2020})]
    assert result["skill_drought"] == pytest.approx(0.5)
    assert result["skill_normal"] == pytest.approx(0.25)
    assert result["ci_drought"] == result["ci_normal"] == [0.05, 0.65]
    assert result["shortfall_rows"] == 4
    assert result["shortfall_hit_rate"] == pytest.approx(3 / 4)
    assert result["per_crop"][0] == {"crop": "Rice", "n": 100, "skill": pytest.approx(0.5)}
    assert [row["year"] for row in result["per_year"]] == [2002, 2009, 2012, 2014, 2015, 2020]

    empty = drought.drought_results(predictions.iloc[:0], skill, boot_skill)
    assert empty["shortfall_hit_rate"] is None
    assert empty["ci_drought"] == empty["ci_normal"] == [None, None]


def test_exported_drought_skill_matches_shared_skill():
    output = ARTIFACTS / "insights" / "drought.json"
    predictions_path = ARTIFACTS / "loyo_predictions.parquet"
    if not output.is_file():
        pytest.skip("Role C's drought artefact has not been built")
    if not predictions_path.is_file():
        pytest.skip("The shared LOYO predictions are missing")

    from core.model import skill

    predictions = pd.read_parquet(predictions_path)
    cohort = predictions.loc[
        predictions["season"].eq("Kharif") & predictions["crop_year"].isin(drought.DROUGHT_YEARS)
    ]
    expected = skill(cohort) if len(cohort) else None
    actual = json.loads(output.read_text(encoding="utf-8"))["skill_drought"]
    assert actual == (pytest.approx(expected) if pd.notna(expected) else None)
