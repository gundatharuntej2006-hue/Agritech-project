# core/power.py -- shared helper, imported by step A4 and by the API
import json
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path("data/raw/power")


def load_daily(point_id, base=OUT):
    p = json.loads((Path(base) / f"{point_id}.json").read_text())["properties"]["parameter"]
    d = pd.DataFrame(p)
    d.index = pd.to_datetime(d.index, format="%Y%m%d")
    return d.replace(-999.0, np.nan)  # POWER uses -999 for missing
