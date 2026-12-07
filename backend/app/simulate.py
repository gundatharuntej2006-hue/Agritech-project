"""Endpoint 8, POST /api/simulate - what-if on a past season (guide B2).

Shifts the season's daily temperature and scales its daily rainfall (NASA POWER and IMD columns),
recomputes the features with the SAME core functions used in training (weather.py), and asks the
model again.
"""
import math

import pandas as pd
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from . import state as st
from .state import S, require_model
from .util import crop_skill, reliable, select
from .weather import recompute

router = APIRouter(tags=["simulator"])


class SimIn(BaseModel):
    # a misspelt field (e.g. "dt" for temp_delta_c) is a 422, never a silent "no change"
    model_config = ConfigDict(extra="forbid")
    state: str
    district: str
    crop: str
    season: str
    year: int
    temp_delta_c: float = Field(0, ge=-3, le=3)
    rain_delta_pct: float = Field(0, ge=-50, le=50)


def _features(daily, r, season, year, dt, dp):
    return recompute(daily, r.lat, r.point_id, season, year, S["normals"], S.get("imd_normals"), dt, dp)


@router.post("/simulate")
def simulate(q: SimIn):
    require_model()
    r = select(state=q.state, district=q.district, crop=q.crop, season=q.season, crop_year=q.year).iloc[0]
    path = st.ART / "daily" / f"{r.point_id}.parquet"
    if not path.exists():
        raise HTTPException(503, detail=f"daily weather missing for point {r.point_id}")
    daily = pd.read_parquet(path)
    b = S["bundle"]
    X = pd.DataFrame([{k: (r[k] if k.endswith("_code") else f.get(k)) for k in b["features"]}
                      for f in (_features(daily, r, q.season, q.year, 0, 0),
                                _features(daily, r, q.season, q.year, q.temp_delta_c, q.rain_delta_pct))])
    a_obs, a_hat = (float(v) for v in b["model"].predict(X.fillna(pd.Series(b["medians"]))))
    meta = S["meta_by_name"]
    x = X.iloc[1]
    outside = [k for k in b["features"]
               if k in meta and pd.notna(x[k]) and not meta[k]["min"] <= x[k] <= meta[k]["max"]]
    y_trend = float(r.y_trend)
    return {"y_trend": y_trend, "y_hat": y_trend * math.exp(a_hat), "a_hat": a_hat,
            "actual": float(r.yield_t_ha), "confidence": "low" if outside else "normal",
            "is_demo": S["status"] == "demo",
            # extras (not in the minimum contract, safe to ignore)
            "a_hat_observed": a_obs, "y_hat_observed": y_trend * math.exp(a_obs),
            "change_vs_observed_pct": 100 * math.expm1(a_hat - a_obs),
            "out_of_range": outside, "crop_reliable": reliable(crop_skill(q.crop))}
