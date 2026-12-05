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
IMD_COLUMNS = {"IMD_rain": "rain", "IMD_tmax": "tmax", "IMD_tmin": "tmin"}


def seasonal_weather(panel, load_daily, window, season_features, scenarios, *, imd_features=None):
    weather_keys = panel[[*WEATHER_KEY, "lat"]].drop_duplicates()
    if weather_keys.duplicated(WEATHER_KEY).any():
        raise ValueError("A point, season and year must have one latitude")

    records = []
    for point_id, seasons in weather_keys.groupby("point_id", sort=False):
        daily = load_daily(point_id).sort_index()
        if imd_features is not None:
            missing = IMD_COLUMNS.keys() - set(daily.columns)
            if missing:
                raise ValueError(f"Daily weather for {point_id} is missing IMD columns: {sorted(missing)}")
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
                rain_scale = 1 + rain_delta / 100
                shifted["PRECTOTCORR"] = shifted["PRECTOTCORR"] * rain_scale
                features = season_features(shifted, season.lat)
                if imd_features is not None:
                    imd = observed[list(IMD_COLUMNS)].rename(columns=IMD_COLUMNS)
                    imd = imd.assign(
                        rain=imd["rain"] * rain_scale,
                        tmax=imd["tmax"] + temp_delta,
                        tmin=imd["tmin"] + temp_delta,
                    )
                    features.update(imd_features(imd))
                records.append({
                    **features,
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
    limits = {
        name: (metadata[name]["min"], metadata[name]["max"])
        for name in features if name in metadata
        and pd.notna(metadata[name]["min"]) and pd.notna(metadata[name]["max"])
    }

    def predict(name):
        scenario_weather = weather.loc[weather["scenario"].eq(name)].drop(columns="scenario")
        rows = panel[keys].merge(
            scenario_weather, on=WEATHER_KEY, how="left", validate="m:1", indicator=True
        )
        if not rows["_merge"].eq("both").all():
            raise ValueError(f"Incomplete weather features for scenario {name}")
        inputs = rows[features]
        predictions = np.asarray(model.predict(inputs.fillna(medians)), dtype=float)
        # Four-month seasons have no fifth-month observation to compare with the range.
        outside = pd.DataFrame({
            feature: inputs[feature].notna() & ~inputs[feature].between(*bounds).fillna(False)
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


def recompute_weather(artifacts, panel, features, scenarios):
    from core.features import departures_df, season_features
    from core.seasons import window

    uses_imd = any(name.startswith("imd_") for name in features)
    imd_features = None
    if uses_imd:
        from core.features import imd_departures, imd_features

        imd_normals = pd.read_parquet(artifacts / "imd_normals.parquet")

    def load_daily(point_id):
        return pd.read_parquet(artifacts / "daily" / f"{point_id}.parquet")

    weather = seasonal_weather(
        panel, load_daily, window, season_features, scenarios, imd_features=imd_features
    )
    weather = departures_df(weather, pd.read_parquet(artifacts / "normals.parquet"))
    if uses_imd:
        weather = imd_departures(weather, imd_normals)
    return weather


def run(artifacts, *, scenarios=SCENARIOS):
    panel = pd.read_parquet(artifacts / "panel_ui.parquet")
    panel = panel.loc[panel["crop_year"].between(*BASELINE_YEARS)]
    if panel.empty or panel.duplicated([*SERIES, "crop_year"]).any():
        raise ValueError("Expected unique district, crop, season and year rows in the baseline")

    bundle = joblib.load(artifacts / "model.joblib")
    weather = recompute_weather(
        artifacts, panel, bundle["features"], {"base": (0, 0), **scenarios}
    )
    impacts = scenario_impacts(
        panel,
        bundle,
        read_json(artifacts / "feature_meta.json"),
        read_json(artifacts / "metrics.json"),
        weather,
        scenarios,
    )
    output = artifacts / "insights" / "scenarios.parquet"
    write_artifact(output, lambda path: impacts.to_parquet(path, index=False))
    return output


if __name__ == "__main__":
    print(run(ARTIFACTS))
