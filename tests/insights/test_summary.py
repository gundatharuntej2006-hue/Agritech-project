from datetime import datetime, timezone
from importlib import import_module

import joblib
import pandas as pd
import pytest

from insights.common import ARTIFACTS, SCENARIOS, read_json, write_json


summary = import_module("insights.05_summary")
vulnerability = import_module("insights.02_vulnerability")


def test_summary_agrees_with_its_source_files(tmp_path):
    directory = tmp_path / "insights"
    directory.mkdir()
    scenarios = pd.DataFrame([
        (name, state, district, crop, "Kharif", trusted, impact, share, 500)
        for name in SCENARIOS
        for state, district, crop, trusted, impact, share in [
            ("Karnataka", "Belagavi", "Rice", True, -20, 0.5),
            ("Maharashtra", "Pune", "Wheat", True, -10, 0.75),
            ("Odisha", "Cuttack", "Maize", False, -99, 0.0),
        ]
    ], columns=[
        "scenario", "state", "district", "crop", "season", "reliable", "impact_pct",
        "out_of_range_share", "area_ha",
    ])
    scenarios.to_parquet(directory / "scenarios.parquet", index=False)
    ranked = pd.read_csv(vulnerability.run(tmp_path))
    drought = {
        "years": [2002, 2009, 2014, 2015],
        "skill_drought": 0.1,
        "ci_drought": [0.01, 0.2],
        "skill_normal": 0.05,
        "ci_normal": [-0.02, 0.08],
        "shortfall_hit_rate": 0.4,
        "per_year": [],
    }
    write_json(directory / "drought.json", drought)
    write_json(directory / "response_curves.json", {
        "Rice": {"t_max": {"x": [35], "effect_pct": [0]}},
        "Wheat": {"p_tot": {"x": [300], "effect_pct": [0]}},
    })
    write_json(tmp_path / "metrics.json", {"is_demo": True})
    joblib.dump({"version": "demo-v1"}, tmp_path / "model.joblib")

    result = read_json(summary.run(tmp_path, artifact_release="artifacts-demo-v2"))
    assert result["is_demo"] is True
    assert result["model_version"] == "demo-v1"
    assert result["artifact_release"] == "artifacts-demo-v2"
    assert datetime.fromisoformat(result["created"]).tzinfo == timezone.utc
    assert result["baseline_years"] == [2011, 2020]
    assert [item["name"] for item in result["scenarios"]] == list(SCENARIOS)
    assert all(item["median_impact_pct"] == -15 for item in result["scenarios"])
    assert all(item["share_out_of_range"] == 0.625 for item in result["scenarios"])
    assert result["top_vulnerable"] == ranked[summary.TOP_DISTRICT_FIELDS].to_dict("records")
    assert result["drought"] == {name: drought[name] for name in summary.DROUGHT_KEYS}
    assert result["curves"] == {"crops": ["Rice", "Wheat"], "features": ["p_tot", "t_max"]}

    no_reliable = scenarios.assign(reliable=False)
    no_reliable.to_parquet(directory / "scenarios.parquet", index=False)
    vulnerability.run(tmp_path)
    result = read_json(summary.run(tmp_path))
    assert "artifact_release" not in result
    assert not result["top_vulnerable"]
    assert all(item["median_impact_pct"] is None for item in result["scenarios"])
    assert all(item["share_out_of_range"] is None for item in result["scenarios"])


def test_published_summary_agrees_with_the_published_ranking_and_scenarios():
    directory = ARTIFACTS / "insights"
    if not (directory / "insights.json").is_file():
        pytest.skip("Role C's summary artefact has not been built")

    result = read_json(directory / "insights.json")
    ranked = pd.read_csv(directory / "vulnerability.csv")
    scenarios = pd.read_parquet(directory / "scenarios.parquet")
    assert scenarios["impact_pct"].map(lambda value: abs(value) < float("inf")).all()
    assert {item["name"] for item in result["scenarios"]} == set(scenarios["scenario"])
    assert result["top_vulnerable"] == ranked.head(10)[summary.TOP_DISTRICT_FIELDS].to_dict("records")
