"""Build the matched-district GeoJSON for the report and frontend."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DISTRICT = ["state", "district"]
GADM_DISTRICT = ["gadm_state", "gadm_district"]


def build_map(boundaries, district_map, vulnerability, output):
    for source in (boundaries, district_map):
        if not source.is_file():
            raise FileNotFoundError(f"Required map input is missing: {source}")
    shapes = gpd.read_file(boundaries, columns=["NAME_1", "NAME_2"]).rename(
        columns={"NAME_1": "gadm_state", "NAME_2": "gadm_district"}
    )
    shapes = shapes.to_crs("EPSG:4326")
    for column in GADM_DISTRICT:
        shapes[column] = shapes[column].str.strip().str.title()
    shapes = shapes.dissolve(by=GADM_DISTRICT, as_index=False)
    matches = pd.read_parquet(district_map, columns=[*DISTRICT, *GADM_DISTRICT, "point_id"])
    matches = matches.dropna(subset=[*GADM_DISTRICT, "point_id"])
    if matches.duplicated(DISTRICT).any():
        raise ValueError("District matching contains duplicate state–district keys.")
    joined = matches.merge(shapes, on=GADM_DISTRICT, how="left", validate="many_to_one")
    geo = gpd.GeoDataFrame(joined, geometry="geometry", crs=shapes.crs)
    if geo.empty:
        raise ValueError("No matched districts were found.")
    missing = geo.geometry.isna() | geo.geometry.is_empty
    if missing.any():
        sample = geo.loc[missing, GADM_DISTRICT].head().to_dict("records")
        raise ValueError(f"{missing.sum()} matched districts lack GADM geometry. Examples: {sample}")
    geo = geo.drop(columns=GADM_DISTRICT)
    geo["geometry"] = geo.geometry.simplify(0.02, preserve_topology=True)

    if vulnerability.is_file():
        ranking = pd.read_csv(vulnerability, usecols=[*DISTRICT, "impact_pct", "rank"])
        coverage = ranking.merge(geo[DISTRICT], on=DISTRICT, how="left", indicator=True, validate="one_to_one")
        if coverage["_merge"].eq("left_only").any():
            raise ValueError("The vulnerability ranking contains districts missing from the matched geometry.")
        geo = geo.merge(ranking, on=DISTRICT, how="left", validate="one_to_one")
    else:
        geo["impact_pct"] = None
        geo["rank"] = None

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as directory:
        temporary = Path(directory) / output.name
        geo.to_file(temporary, driver="GeoJSON", index=False, layer_options={"RFC7946": "YES"})
        temporary.replace(output)
    return len(geo)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boundaries", type=Path, default=ROOT / "data/raw/gadm41_IND_2.shp")
    parser.add_argument("--district-map", type=Path, default=ROOT / "data/interim/district_map.parquet")
    parser.add_argument("--artifacts", type=Path, default=ROOT / "artifacts")
    args = parser.parse_args()
    insights = args.artifacts / "insights"
    output = insights / "districts.geojson"
    try:
        count = build_map(args.boundaries, args.district_map, insights / "vulnerability.csv", output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Cannot build district map. {error}\n")
    print(f"Wrote {count} matched districts to {output}")


if __name__ == "__main__":
    main()
