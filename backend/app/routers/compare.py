"""Endpoint 9: every crop of one district, season and year - actual vs modelled anomaly."""
import numpy as np
from fastapi import APIRouter

from ..state import S, require_model
from ..util import crop_skill, reliable, select

router = APIRouter(prefix="/compare", tags=["compare"])


@router.get("/crops")
def compare_crops(state: str, district: str, season: str, year: int):
    require_model()
    d = select(state=state, district=district, season=season, crop_year=year).sort_values("crop")
    b = S["bundle"]
    a_hat = b["model"].predict(d[b["features"]].fillna(b["medians"]))
    out = []
    for (_, r), ah in zip(d.iterrows(), a_hat):
        sk = crop_skill(r.crop)
        out.append({"crop": r.crop, "yield_t_ha": float(r.yield_t_ha), "y_trend": float(r.y_trend),
                    "a": float(r.a), "a_hat": float(ah), "y_hat": float(r.y_trend * np.exp(ah)),
                    "skill": sk["skill"] if sk else None, "ci": sk["ci"] if sk else [None, None],
                    "reliable": reliable(sk)})
    return out
