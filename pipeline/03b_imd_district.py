# pipeline/03b_imd_district.py -- A3b: IMD gridded rain (0.25 deg) and Tmax/Tmin (1 deg) averaged over each district
# Rain: mean of all grid cells whose centre lies inside the district polygon (nearest land cell if none).
# Temperature: inverse-distance mean of land cells within 0.75 deg of the polygon (nearest cell if none).
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import yaml

cfg = yaml.safe_load(open("config/config.yaml"))
Y0, Y1 = cfg["years"]["start"], cfg["years"]["end"] + 1      # +1: Rabi/Winter windows reach into Y+1
RAIN, TEMP, OUT = Path("data/raw/imd_rain"), Path("data/raw/imd_temp"), Path("data/interim/imd_daily")
OUT.mkdir(parents=True, exist_ok=True)
R_LAT, R_LON = 6.5 + 0.25 * np.arange(129), 66.5 + 0.25 * np.arange(135)
T_LAT, T_LON = 7.5 + np.arange(31), 67.5 + np.arange(31)


def read(path, ny, nx, missing):
    """IMD binary: float32, (day, lat, lon). Missing: rain -999 ("low"), temperature 99.9 ("high")."""
    a = np.fromfile(path, "<f4").reshape(-1, ny, nx).astype(float)
    a[(a <= -998) if missing == "low" else (a >= 99)] = np.nan
    return a


g = gpd.read_file("data/raw/gadm41_IND_2.shp")[["NAME_1", "NAME_2", "geometry"]]
g.columns = ["gadm_state", "gadm_district", "geometry"]
for c in ("gadm_state", "gadm_district"):
    g[c] = g[c].str.strip().str.title()
g = g.dissolve(by=["gadm_state", "gadm_district"], as_index=False)          # same as step A2
dm = pd.read_parquet("data/interim/district_map.parquet").drop_duplicates("point_id")
g = g.merge(dm[["gadm_state", "gadm_district", "point_id", "lat", "lon"]], on=["gadm_state", "gadm_district"])

# land masks from one year
r0 = read(RAIN / f"RF25_{Y0}.grd", 129, 135, "low")
t0 = read(TEMP / f"Max_{Y0}.grd", 31, 31, "high")
r_land, t_land = ~np.isnan(r0[0]), ~np.isnan(t0[0])
rp = gpd.GeoSeries(gpd.points_from_xy(*[x.ravel() for x in np.meshgrid(R_LON, R_LAT)]), crs=4326)
r_ij = np.array(np.unravel_index(np.arange(rp.size), (129, 135))).T


def rain_cells(poly, lat, lon):
    inside = np.where(rp.within(poly).to_numpy() & r_land.ravel())[0]
    if len(inside):
        return r_ij[inside]
    li, lj = np.where(r_land)
    k = np.argmin((R_LAT[li] - lat) ** 2 + (R_LON[lj] - lon) ** 2)
    return np.array([[li[k], lj[k]]])


def temp_weights(poly, lat, lon):
    li, lj = np.where(t_land)
    b = poly.buffer(0.75)
    pts = gpd.GeoSeries(gpd.points_from_xy(T_LON[lj], T_LAT[li]), crs=4326)
    keep = pts.within(b).to_numpy()
    if not keep.any():
        keep = np.zeros(len(li), bool); keep[np.argmin((T_LAT[li] - lat) ** 2 + (T_LON[lj] - lon) ** 2)] = True
    d = np.sqrt((T_LAT[li[keep]] - lat) ** 2 + (T_LON[lj[keep]] - lon) ** 2) + 0.1
    return li[keep], lj[keep], (1 / d) / (1 / d).sum()


cells = {r.point_id: (rain_cells(r.geometry, r.lat, r.lon), temp_weights(r.geometry, r.lat, r.lon))
         for r in g.itertuples()}
print(f"{len(cells)} districts; median rain cells per district "
      f"{int(np.median([len(c[0]) for c in cells.values()]))}")

series = {pid: [] for pid in cells}
for y in range(Y0, Y1 + 1):
    rain = read(RAIN / f"RF25_{y}.grd", 129, 135, "low")
    tx, tn = read(TEMP / f"Max_{y}.grd", 31, 31, "high"), read(TEMP / f"Min_{y}.grd", 31, 31, "high")
    days = pd.date_range(f"{y}-01-01", periods=rain.shape[0])
    for pid, (rc, (ti, tj, w)) in cells.items():
        series[pid].append(pd.DataFrame({
            "rain": np.nanmean(rain[:, rc[:, 0], rc[:, 1]], axis=1),
            "tmax": np.nansum(tx[:, ti, tj] * w, axis=1) / np.sum(w * ~np.isnan(tx[:, ti, tj]), axis=1),
            "tmin": np.nansum(tn[:, ti, tj] * w, axis=1) / np.sum(w * ~np.isnan(tn[:, ti, tj]), axis=1)},
            index=days))
    print(y, end=" ", flush=True)
for pid, parts in series.items():
    pd.concat(parts).to_parquet(OUT / f"{pid}.parquet")
print(f"\nwrote {len(series)} district series to {OUT}")
