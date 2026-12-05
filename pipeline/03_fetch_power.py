# pipeline/03_fetch_power.py  -- A3: NASA POWER daily per point (resume-safe)
import time
from pathlib import Path

import pandas as pd
import requests
import yaml

cfg = yaml.safe_load(open("config/config.yaml"))
URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
OUT = Path("data/raw/power"); OUT.mkdir(parents=True, exist_ok=True)

points = pd.read_parquet("data/interim/district_map.parquet")[["point_id", "lat", "lon"]]
points = points.drop_duplicates("point_id")
for i, r in enumerate(points.itertuples(), 1):
    f = OUT / f"{r.point_id}.json"
    if f.exists():
        continue
    for attempt in range(4):  # retry transient network/server errors
        try:
            resp = requests.get(URL, timeout=180, params={
                "parameters": ",".join(cfg["power"]["params"]), "community": "AG",
                "latitude": r.lat, "longitude": r.lon,
                "start": cfg["power"]["start"], "end": cfg["power"]["end"], "format": "JSON"})
            resp.raise_for_status()
            break
        except requests.RequestException as e:
            if attempt == 3:
                raise
            print(f"point {r.point_id}: {e}; retrying"); time.sleep(30 * (attempt + 1))
    f.write_text(resp.text)
    print(f"{i}/{len(points)} point {r.point_id}")
    time.sleep(1)  # be polite to the public API
