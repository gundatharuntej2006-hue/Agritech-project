"""Endpoints 6-7: yield and seasonal-weather history of one selection."""
from fastapi import APIRouter

from ..state import S, require_model
from ..util import records, select

router = APIRouter(prefix="/history", tags=["history"])


@router.get("/yield")
def yield_history(state: str, district: str, crop: str, season: str):
    require_model()
    d = select(state=state, district=district, crop=crop, season=season)
    return records(d[["crop_year", "yield_t_ha", "y_trend", "a"]].sort_values("crop_year"))


@router.get("/weather")
def weather_history(state: str, district: str, season: str):
    """Season features by year for the district's weather point, plus the training-era normals."""
    require_model()
    d = select(state=state, district=district, season=season)
    names = [m["name"] for m in S["meta"] if m["name"] in d.columns]
    years = d.drop_duplicates("crop_year").sort_values("crop_year")[["crop_year", *names]]
    pid = d.point_id.iloc[0]
    normals = {}
    for n in (S["normals"], S.get("imd_normals")):  # imd_normals: model v3 (keys imd_p_tot, ...)
        if n is None:
            continue
        n = n[(n.point_id == pid) & (n.season == season)]
        if len(n):
            normals.update({k[3:]: float(v) for k, v in n.iloc[0].items() if k.startswith("mu_")})
    return {"point_id": pid.item() if hasattr(pid, "item") else pid,
            "years": records(years), "normals": normals}
