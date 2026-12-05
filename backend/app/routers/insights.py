"""Endpoints 15-18: read-only views of Role C's files in artifacts/insights/.

They return 404 {"status": "pending"} until Role C delivers, and also when insights.json was built
on a different model version than the one loaded (stale insights must never be shown).
"""
import json
from pathlib import Path
from typing import Optional

import pandas as pd
from fastapi import APIRouter, HTTPException

from .. import state
from ..util import records

router = APIRouter(prefix="/insights", tags=["insights"])
INS: Optional[Path] = None  # tests may point this elsewhere; default is <ARTIFACT_DIR>/insights


def _dir() -> Path:
    return INS if INS is not None else state.ART / "insights"


def readiness():
    """(ready, detail). Ready = insights.json exists and matches the loaded model."""
    f = _dir() / "insights.json"
    if not f.exists():
        return False, "insights.json not delivered yet"
    if state.S["status"] not in ("trained", "demo"):
        return False, f"model not loaded ({state.S['status']})"
    try:
        ins = json.load(open(f, encoding="utf-8"))
    except Exception as e:
        return False, f"insights.json unreadable: {e}"
    if ins.get("model_version") != state.S.get("version"):
        return False, (f"insights built on model {ins.get('model_version')!r}, loaded model is "
                       f"{state.S.get('version')!r} - rerun insights/01-05")
    return True, ""


def _need(name):
    ok, detail = readiness()
    f = _dir() / name
    if not ok or not f.exists():
        raise HTTPException(404, detail={"status": "pending",
                                         "detail": detail or f"{name} not delivered yet"})
    return f


@router.get("/summary")
def summary():
    return json.load(open(_need("insights.json"), encoding="utf-8"))


@router.get("/scenarios")
def scenarios(state_name: str, district: str):
    d = pd.read_parquet(_need("scenarios.parquet"))
    return records(d[(d.state == state_name) & (d.district == district)])


@router.get("/vulnerability")
def vulnerability(limit: int = 50):
    return records(pd.read_csv(_need("vulnerability.csv")).head(limit))


@router.get("/curves")
def curves(crop: str):
    c = json.load(open(_need("response_curves.json"), encoding="utf-8"))
    if crop not in c:
        raise HTTPException(404, detail=f"no curves for crop {crop!r}")
    return c[crop]
