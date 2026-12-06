# pipeline/02_geo_match.py  -- A2: GADM centroids + district name matching
import geopandas as gpd
import pandas as pd
import yaml
from rapidfuzz import process
from rapidfuzz.distance import JaroWinkler

cfg = yaml.safe_load(open("config/config.yaml"))

g = gpd.read_file("data/raw/gadm41_IND_2.shp")[["NAME_1", "NAME_2", "geometry"]]
g.columns = ["state", "district", "geometry"]
g["state"], g["district"] = g.state.str.title(), g.district.str.title()
g = g.dissolve(by=["state", "district"], as_index=False)  # some districts are split into several rows
cent = g.to_crs("ESRI:102028").geometry.centroid.to_crs(4326)  # equal-area centroid
g["lat"], g["lon"] = cent.y.round(4), cent.x.round(4)
g["point_id"] = range(len(g))

ALIAS = {(r.state, r.crop_district): r.gadm_district  # hand-curated renamings
         for r in pd.read_csv("config/district_aliases.csv").itertuples()}


def match_in(state, name):
    cands = g.loc[g.state == state, "district"].tolist()
    if name in cands:
        return name, "exact"
    if (state, name) in ALIAS:  # empty gadm_district = known wrong match / new district: drop
        a = ALIAS[(state, name)]
        return (None, "alias_drop") if pd.isna(a) else (a, "alias")
    best = process.extractOne(name, cands, scorer=JaroWinkler.normalized_similarity,
                              score_cutoff=cfg["match"]["jw_threshold"])
    return (best[0], "fuzzy") if best else (None, "unmatched")


def match(state, name):
    d, how = match_in(state, name)
    if d is None and how != "alias_drop" and state == "Andhra Pradesh":  # pre-2014 Telangana districts
        d, how = match_in("Telangana", name)
        if d is not None:
            return "Telangana", d, how + "_telangana"
    return state, d, how


crops = pd.read_parquet("data/interim/crops_clean.parquet")
keys = crops[["state", "district"]].drop_duplicates().reset_index(drop=True)
keys[["gadm_state", "gadm_district", "how"]] = [match(s, d) for s, d in zip(keys.state, keys.district)]
keys.to_csv("data/interim/district_match_report.csv", index=False)  # review fuzzy rows by hand!

dmap = keys.dropna(subset=["gadm_district"]).merge(
    g[["state", "district", "point_id", "lat", "lon"]]
    .rename(columns={"state": "gadm_state", "district": "gadm_district"}),
    on=["gadm_state", "gadm_district"], how="left", validate="m:1")
dmap.to_parquet("data/interim/district_map.parquet", index=False)

lost = crops.merge(keys[keys.gadm_district.isna()], on=["state", "district"])
print(keys.how.value_counts().to_string())
print(f"crop records lost to unmatched districts: {len(lost)} of {len(crops)}")
