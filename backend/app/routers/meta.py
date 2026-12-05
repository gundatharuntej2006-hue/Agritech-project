"""Endpoints 3-5: selector values and feature metadata."""
from typing import Optional

from fastapi import APIRouter, HTTPException

from ..state import S, require_model

router = APIRouter(prefix="/meta", tags=["meta"])


@router.get("/options")
def options(state: Optional[str] = None, district: Optional[str] = None):
    """Values that have data. Pass state (and district) to narrow crops, seasons and years."""
    require_model()
    p = S["panel"]
    if state:
        p = p[p.state == state]
    if district:
        p = p[p.district == district]
    if p.empty:
        raise HTTPException(404, detail="no data for this state/district")
    return {"states": sorted(S["panel"].state.unique().tolist()),
            "crops": sorted(p.crop.unique().tolist()),
            "seasons": sorted(p.season.unique().tolist()),
            "years": sorted(int(y) for y in p.crop_year.unique()),
            "train_end": S["metrics"]["years"]["train_end"]}


@router.get("/districts")
def districts(state: str):
    require_model()
    d = S["panel"].loc[S["panel"].state == state, "district"].unique().tolist()
    if not d:
        raise HTTPException(404, detail=f"no data for state {state!r}")
    return sorted(d)


@router.get("/features")
def features():
    require_model()
    return S["meta"]
