"""Evaluate Kharif drought-year skill using leave-one-year-out predictions."""

import sys
from pathlib import Path

import pandas as pd

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from insights.common import ARTIFACTS, finite_number, write_json


DROUGHT_YEARS = (2002, 2009, 2014, 2015)
LOYO_YEARS = (2002, 2020)
SHORTFALL_LOG_RATIO = -0.223  # Rounded ln(0.8), shared with the Role B audit.


def drought_results(predictions, skill, boot_skill):
    kharif = predictions.loc[
        predictions["season"].eq("Kharif") & predictions["crop_year"].between(*LOYO_YEARS)
    ]
    is_drought = kharif["crop_year"].isin(DROUGHT_YEARS)
    drought, normal = kharif.loc[is_drought], kharif.loc[~is_drought]

    def score(rows):
        return finite_number(skill(rows)) if len(rows) else None

    def summary(rows):
        estimate = score(rows)
        if estimate is None or rows["crop_year"].nunique() < 2:
            return estimate, [None, None]
        return estimate, [finite_number(bound) for bound in boot_skill(rows, by="crop_year")]

    drought_skill, drought_ci = summary(drought)
    normal_skill, normal_ci = summary(normal)
    shortfalls = kharif.loc[kharif["a"].le(SHORTFALL_LOG_RATIO)]
    return {
        "years": list(DROUGHT_YEARS),
        "skill_drought": drought_skill,
        "ci_drought": drought_ci,
        "skill_normal": normal_skill,
        "ci_normal": normal_ci,
        "shortfall_rows": len(shortfalls),
        "shortfall_hit_rate": finite_number(shortfalls["a_hat"].lt(0).mean()),
        "per_year": [
            {
                "year": int(year), "n": len(rows), "skill": score(rows),
                "mean_a": finite_number(rows["a"].mean()),
            }
            for year, rows in kharif.groupby("crop_year", sort=True)
        ],
        "per_crop": [
            {"crop": crop, "n": len(rows), "skill": score(rows)}
            for crop, rows in drought.groupby("crop", sort=True, observed=True)
            if len(rows) >= 100
        ],
    }


def run(artifacts):
    from core.model import boot_skill, skill

    predictions = pd.read_parquet(artifacts / "loyo_predictions.parquet")
    output = artifacts / "insights" / "drought.json"
    write_json(output, drought_results(predictions, skill, boot_skill))
    return output


if __name__ == "__main__":
    print(run(ARTIFACTS))
