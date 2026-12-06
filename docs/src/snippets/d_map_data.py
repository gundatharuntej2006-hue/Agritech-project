# figures/make_map_data.py  (Role D) -- simplified district map carrying point_id, vulnerability and skill
from pathlib import Path
import geopandas as gpd, pandas as pd

ART = Path("artifacts"); OUT = ART / "insights"
g = gpd.read_file("data/raw/gadm41_IND_2.shp")[["NAME_1", "NAME_2", "geometry"]]
g.columns = ["gadm_state", "gadm_district", "geometry"]
for c in ("gadm_state", "gadm_district"):
    g[c] = g[c].str.strip().str.title()
g = g.dissolve(by=["gadm_state", "gadm_district"], as_index=False)       # same as step A2
dm = pd.read_parquet("data/interim/district_map.parquet")                # Role A's matching
g = g.merge(dm[["state", "district", "gadm_state", "gadm_district", "point_id"]],
            on=["gadm_state", "gadm_district"], how="inner")
g["geometry"] = g.geometry.simplify(0.02, preserve_topology=True)        # small file for the web

vul = OUT / "vulnerability.csv"
if vul.exists():                                                        # week 7: add values
    g = g.merge(pd.read_csv(vul)[["state", "district", "impact_pct", "rank"]],
                on=["state", "district"], how="left")
    t = pd.read_parquet(ART / "test_predictions.parquet")
    t["eb"], t["em"] = t.a.abs(), (t.a - t.a_hat).abs()
    sk = t.groupby(["state", "district"]).apply(lambda d: 1 - d.em.sum() / d.eb.sum()).rename("skill")
    g = g.merge(sk.reset_index(), on=["state", "district"], how="left")
g.drop(columns=["gadm_state", "gadm_district"]).to_file(OUT / "districts.geojson", driver="GeoJSON")
print(len(g), "districts written")
