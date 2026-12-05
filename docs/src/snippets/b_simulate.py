# backend/app/simulate.py -- what-if: shift a past season's daily weather, recompute features, predict
import math
import pandas as pd
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from core.seasons import window
from core.features import season_features, add_departures, imd_features, imd_departures
from .state import S, ART, require_model

router = APIRouter()


class SimIn(BaseModel):
    state: str; district: str; crop: str; season: str; year: int
    temp_delta_c: float = Field(0, ge=-3, le=3)
    rain_delta_pct: float = Field(0, ge=-50, le=50)


@router.post("/simulate")
def simulate(q: SimIn):
    require_model()
    p = S["panel"]
    row = p[(p.state == q.state) & (p.district == q.district) & (p.crop == q.crop)
            & (p.season == q.season) & (p.crop_year == q.year)]
    if row.empty:
        raise HTTPException(404, "no data for this selection")
    r = row.iloc[0]
    daily = pd.read_parquet(ART / "daily" / f"{int(r.point_id)}.parquet")
    s, e = window(q.season, q.year)
    w = daily.loc[s:e].copy()
    for c in ("T2M", "T2M_MAX", "T2M_MIN", "IMD_tmax", "IMD_tmin"):   # shift NASA and IMD alike
        w[c] += q.temp_delta_c
    for c in ("PRECTOTCORR", "IMD_rain"):
        w[c] *= 1 + q.rain_delta_pct / 100
    f = add_departures(season_features(w, r.lat), S["normals"], r.point_id, q.season)
    imd_w = w[["IMD_rain", "IMD_tmax", "IMD_tmin"]].rename(columns=lambda c: c[4:].lower())
    fi = pd.DataFrame([{"point_id": r.point_id, "season": q.season, **imd_features(imd_w)}])
    f.update(imd_departures(fi, S["imd_normals"]).iloc[0].to_dict())
    b = S["bundle"]
    X = pd.DataFrame([{k: (r[k] if k.endswith("_code") else f.get(k)) for k in b["features"]}])
    a_hat = float(b["model"].predict(X.fillna(pd.Series(b["medians"])))[0])
    low_conf = any(not (S["meta"][k]["min"] <= X.iloc[0][k] <= S["meta"][k]["max"])
                   for k in b["features"] if k in S["meta"] and pd.notna(X.iloc[0][k]))
    return {"y_trend": r.y_trend, "y_hat": r.y_trend * math.exp(a_hat), "a_hat": a_hat,
            "actual": r.yield_t_ha, "confidence": "low" if low_conf else "normal",
            "is_demo": S["status"] == "demo"}
