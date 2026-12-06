"""Estimate per-crop partial dependence on selected weather features."""

import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from insights.common import ARTIFACTS, read_json, reliable_crops, write_json


WEATHER_FEATURES = ("t_max", "edd30", "p_tot", "d_max", "n_heat", "wb")


def response_curves(panel, model_bundle):
    model = model_bundle["model"]
    features = model_bundle["features"]
    medians = pd.Series(model_bundle["medians"], dtype=float)
    selected_features = [name for name in WEATHER_FEATURES if name in features]
    counts = panel["crop"].value_counts().sort_index()
    crops = counts.sort_values(ascending=False, kind="stable").head(8).index
    curves = {}
    for crop in crops:
        rows = panel.loc[panel["crop"].eq(crop), features].fillna(medians)
        sample = rows.sample(n=min(len(rows), 3000), random_state=42)
        curves[crop] = {}
        for feature in selected_features:
            low, high = sample[feature].quantile([0.05, 0.95])
            if not np.isfinite([low, high]).all():
                raise ValueError(f"Cannot compute a finite grid for {crop}, {feature}")
            grid = np.linspace(low, high, 25)
            # Brute-force partial dependence averages predictions over the same crop rows.
            average = np.array([
                np.mean(model.predict(sample.assign(**{feature: value}))) for value in grid
            ])
            effects = 100 * np.expm1(average - average.mean())
            if not np.isfinite(effects).all():
                raise ValueError(f"Non-finite response curve for {crop}, {feature}")
            curves[crop][feature] = {
                "x": grid.round(3).tolist(),
                "effect_pct": effects.round(2).tolist(),
            }
    return curves


def run(artifacts):
    panel = pd.read_parquet(artifacts / "panel_ui.parquet")
    eligible_crops = reliable_crops(read_json(artifacts / "metrics.json"))
    panel = panel.loc[panel["crop"].isin(eligible_crops)]
    bundle = joblib.load(artifacts / "model.joblib")
    output = artifacts / "insights" / "response_curves.json"
    write_json(output, response_curves(panel, bundle))
    return output


if __name__ == "__main__":
    print(run(ARTIFACTS))
