"""Endpoints 10-14: straight from metrics.json (never recomputed here)."""
from fastapi import APIRouter

from ..state import S, require_model

router = APIRouter(prefix="/research", tags=["research"])


def _m():
    require_model()
    return S["metrics"]


@router.get("/summary")
def summary():
    m = _m()
    return {k: m.get(k) for k in ("version", "created", "is_demo", "years", "data", "selection", "test")}


@router.get("/ablation")
def ablation():
    m = _m()
    return {"ablation": m.get("ablation", []), "experiment1": m.get("experiment1", {})}


@router.get("/per-crop")
def per_crop():
    m = _m()
    return {"per_crop": m.get("per_crop", []), "per_season": m.get("per_season", [])}


@router.get("/importance")
def importance():
    return _m().get("importance", {})


@router.get("/spatial")
def spatial():
    m = _m()
    return {"spatial": m.get("spatial", {}), "loyo": m.get("loyo", {})}
