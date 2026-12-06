# backend/app/state.py -- loads artefacts once; decides the model state
import json, os
from pathlib import Path
import joblib, pandas as pd
from fastapi import HTTPException

ART = Path(os.environ.get("ARTIFACT_DIR", "artifacts"))
S = {"status": "training_required", "detail": "artefacts not loaded"}


def load():
    S.clear()
    need = ["model.joblib", "metrics.json", "panel_ui.parquet", "normals.parquet", "imd_normals.parquet",
            "feature_meta.json"]
    missing = [f for f in need if not (ART / f).exists()]
    if missing:
        S.update(status="training_required", detail=f"missing: {missing}")
        return
    try:
        S["bundle"] = joblib.load(ART / "model.joblib")
        S["metrics"] = json.load(open(ART / "metrics.json", encoding="utf-8"))
        S["panel"] = pd.read_parquet(ART / "panel_ui.parquet")
        S["normals"] = pd.read_parquet(ART / "normals.parquet")
        S["imd_normals"] = pd.read_parquet(ART / "imd_normals.parquet")
        S["meta"] = json.load(open(ART / "feature_meta.json", encoding="utf-8"))
        demo = S["metrics"].get("is_demo", False)
        S.update(status="demo" if demo else "trained", detail="", version=S["bundle"]["version"])
    except Exception as e:  # a broken file must never look like a trained model
        S.clear(); S.update(status="error", detail=str(e))


def require_model():
    if S["status"] not in ("trained", "demo"):
        raise HTTPException(503, detail={"status": S["status"], "detail": S["detail"]})
