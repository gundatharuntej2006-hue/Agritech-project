"""Publish the Role C summary for the API, audit, figures and report."""

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from insights.common import (
    ARTIFACTS, BASELINE_YEARS, SCENARIOS, finite_number, read_json, write_json,
)


DROUGHT_KEYS = (
    "years", "skill_drought", "ci_drought", "skill_normal", "ci_normal", "shortfall_hit_rate",
)
TOP_DISTRICT_FIELDS = ["state", "district", "impact_pct", "main_crop"]


def build_summary(scenarios, ranked, drought, curves, *, model_version, is_demo):
    if set(scenarios["scenario"]) != set(SCENARIOS):
        raise ValueError("The scenario artefact must contain exactly the five published scenarios")

    reliable = scenarios.loc[scenarios["reliable"]]
    scenario_results = []
    for name, (temperature, rainfall) in SCENARIOS.items():
        subset = reliable.loc[reliable["scenario"].eq(name)]
        scenario_results.append({
            "name": name,
            "temp_delta_c": temperature,
            "rain_delta_pct": rainfall,
            "median_impact_pct": finite_number(subset["impact_pct"].median()),
            "share_out_of_range": finite_number(subset["out_of_range_share"].mean()),
        })

    return {
        "version": "1.0.0",
        "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "is_demo": is_demo,
        "model_version": model_version,
        "baseline_years": list(BASELINE_YEARS),
        "scenarios": scenario_results,
        "top_vulnerable": ranked.head(10)[TOP_DISTRICT_FIELDS].to_dict("records"),
        "drought": {name: drought[name] for name in DROUGHT_KEYS},
        "curves": {
            "crops": list(curves),
            "features": sorted({feature for crop_curves in curves.values() for feature in crop_curves}),
        },
    }


def run(artifacts, *, artifact_release=None):
    directory = artifacts / "insights"
    summary = build_summary(
        pd.read_parquet(directory / "scenarios.parquet"),
        pd.read_csv(directory / "vulnerability.csv"),
        read_json(directory / "drought.json"),
        read_json(directory / "response_curves.json"),
        model_version=joblib.load(artifacts / "model.joblib")["version"],
        is_demo=read_json(artifacts / "metrics.json")["is_demo"],
    )
    if artifact_release is not None:
        summary["artifact_release"] = artifact_release
    output = directory / "insights.json"
    write_json(output, summary)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-release", help="Tag of the input artefact bundle")
    args = parser.parse_args()
    print(run(ARTIFACTS, artifact_release=args.artifact_release))
