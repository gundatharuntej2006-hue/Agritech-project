"""Estimate yield sensitivity to shifts in observed daily weather."""

import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from insights.common import ARTIFACTS, BASELINE_YEARS, SCENARIOS, read_json, write_artifact


SERIES = ["state", "district", "crop", "season"]
WEATHER_KEY = ["point_id", "season", "crop_year"]
TEMPERATURES = ["T2M", "T2M_MAX", "T2M_MIN"]


def seasonal_weather(panel, load_daily, window, season_features, scenarios):
    weather_keys = panel[[*WEATHER_KEY, "lat"]].drop_duplicates()
    if weather_keys.duplicated(WEATHER_KEY).any():
        raise ValueError("A point, season and year must have one latitude")

    records = []
    for point_id, seasons in weather_keys.groupby("point_id", sort=False):
        daily = load_daily(point_id).sort_index()
        for season in seasons.itertuples(index=False):
            start, end = window(season.season, season.crop_year)
            observed = daily.loc[start:end]
            if observed.empty:
                raise ValueError(
                    f"No daily weather for {point_id}, {season.season}, {season.crop_year}"
                )
            for name, (temp_delta, rain_delta) in scenarios.items():
                shifted = observed.copy()
                shifted[TEMPERATURES] = shifted[TEMPERATURES] + temp_delta
                shifted["PRECTOTCORR"] = shifted["PRECTOTCORR"] * (1 + rain_delta / 100)
                records.append({
                    **season_features(shifted, season.lat),
                    "point_id": point_id,
                    "season": season.season,
                    "crop_year": season.crop_year,
                    "scenario": name,
                })
    return pd.DataFrame.from_records(records)


def scenario_impacts(panel, model_bundle, metadata, metrics, weather, scenarios):
    features = model_bundle["features"]
    medians = pd.Series(model_bundle["medians"], dtype=float)
    model = model_bundle["model"]
    identities = [column for column in panel if column.endswith("_code")]
    keys = [*SERIES, "crop_year", "point_id", "area_ha", *identities]
    if isinstance(metadata, list):
        metadata = {feature["name"]: feature for feature in metadata}
    limits = {name: metadata[name] for name in features if name in metadata}

    def predict(name):
        scenario_weather = weather.loc[weather["scenario"].eq(name)].drop(columns="scenario")
        rows = panel[keys].merge(
            scenario_weather, on=WEATHER_KEY, how="left", validate="m:1", indicator=True
        )
        if not rows["_merge"].eq("both").all():
            raise ValueError(f"Incomplete weather features for scenario {name}")
        inputs = rows[features]
        predictions = np.asarray(model.predict(inputs.fillna(medians)), dtype=float)
        outside = pd.DataFrame({
            feature: ~inputs[feature].between(bounds["min"], bounds["max"]).fillna(False)
            for feature, bounds in limits.items()
        }, index=rows.index).any(axis=1)
        return rows, predictions, outside

    _, observed, _ = predict("base")
    reliable_crops = {
        item["crop"] for item in metrics["per_crop"]
        if item["ci"][0] is not None and item["ci"][0] > 0
    }
    outputs = []
    for name in scenarios:
        rows, predictions, outside = predict(name)
        impacts = 100 * np.expm1(predictions - observed)
        if not np.isfinite(impacts).all():
            raise ValueError(f"Non-finite yield impact for scenario {name}")
        rows["impact_pct"] = impacts
        rows["out_of_range"] = outside
        grouped = rows.groupby(SERIES, as_index=False, observed=True).agg(
            impact_pct=("impact_pct", "mean"),
            years=("crop_year", "nunique"),
            out_of_range_share=("out_of_range", "mean"),
            area_ha=("area_ha", "mean"),
        )
        grouped.insert(len(SERIES), "scenario", name)
        grouped["reliable"] = grouped["crop"].isin(reliable_crops)
        outputs.append(grouped)
    return pd.concat(outputs, ignore_index=True)


def run(artifacts, *, scenarios=SCENARIOS):
    from core.features import departures_df, season_features
    from core.seasons import window

    panel = pd.read_parquet(artifacts / "panel_ui.parquet")
    panel = panel.loc[panel["crop_year"].between(*BASELINE_YEARS)]
    if panel.empty or panel.duplicated([*SERIES, "crop_year"]).any():
        raise ValueError("Expected unique district, crop, season and year rows in the baseline")

    def load_daily(point_id):
        return pd.read_parquet(artifacts / "daily" / f"{point_id}.parquet")

    weather = seasonal_weather(
        panel, load_daily, window, season_features, {"base": (0, 0), **scenarios}
    )
    normals = pd.read_parquet(artifacts / "normals.parquet")
    impacts = scenario_impacts(
        panel,
        joblib.load(artifacts / "model.joblib"),
        read_json(artifacts / "feature_meta.json"),
        read_json(artifacts / "metrics.json"),
        departures_df(weather, normals),
        scenarios,
    )
    output = artifacts / "insights" / "scenarios.parquet"
    write_artifact(output, lambda path: impacts.to_parquet(path, index=False))
    return output


if __name__ == "__main__":
    print(run(ARTIFACTS))
