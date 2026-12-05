# backend/app/routers/insights.py -- read-only views of Role C's files
import json
import pandas as pd
from fastapi import APIRouter, HTTPException
from ..state import ART

router = APIRouter(prefix="/insights")
INS = ART / "insights"


def _need(name):
    f = INS / name
    if not f.exists():
        raise HTTPException(404, detail={"status": "pending", "detail": f"{name} not delivered yet"})
    return f


@router.get("/summary")
def summary():
    return json.load(open(_need("insights.json"), encoding="utf-8"))


@router.get("/scenarios")
def scenarios(state_name: str, district: str):
    d = pd.read_parquet(_need("scenarios.parquet"))
    d = d[(d.state == state_name) & (d.district == district)]
    return d.to_dict("records")


@router.get("/vulnerability")
def vulnerability(limit: int = 50):
    return pd.read_csv(_need("vulnerability.csv")).head(limit).to_dict("records")


@router.get("/curves")
def curves(crop: str):
    c = json.load(open(_need("response_curves.json"), encoding="utf-8"))
    if crop not in c:
        raise HTTPException(404, "no curves for this crop")
    return c[crop]
