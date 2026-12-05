"""Small helpers shared by the routers. Nothing here computes a reported number."""
import json

import numpy as np
import pandas as pd
from fastapi import HTTPException

from .state import S


def records(df: pd.DataFrame) -> list[dict]:
    """DataFrame -> JSON-safe list of dicts (NaN -> null, numpy -> python)."""
    return json.loads(df.to_json(orient="records", force_ascii=False))


def select(**eq) -> pd.DataFrame:
    """Rows of panel_ui with exactly these column values; 404 if none."""
    p = S["panel"]
    m = np.ones(len(p), dtype=bool)
    for col, val in eq.items():
        m &= (p[col] == val).to_numpy()
    if not m.any():
        raise HTTPException(404, detail=f"no data for this selection: {eq}")
    return p[m]


def crop_skill(crop: str):
    """metrics.json per_crop entry for this crop, or None."""
    return next((c for c in S["metrics"].get("per_crop", []) if c["crop"] == crop), None)


def reliable(skill) -> bool:
    """Same rule as Role C: a crop is reliable when its hold-out skill CI is above zero."""
    return bool(skill and skill["ci"][0] is not None and skill["ci"][0] > 0)
