"""Loads Role A's artefacts once and decides the model state (guide B2).

status is one of
  trained            real artefacts from Role A's pipeline (metrics.json "is_demo": false)
  demo               fixtures from scripts/make_demo_artifacts.py - always labelled in the UI
  training_required  artefacts missing     -> endpoints 3-14 return 503
  error              artefacts failed to load -> endpoints 3-14 return 503
"""
import json
import os
from pathlib import Path

import joblib
import pandas as pd
from fastapi import HTTPException

from .weather import needs_imd

ART = Path(os.environ.get("ARTIFACT_DIR", "artifacts"))
NEED = ["model.joblib", "metrics.json", "panel_ui.parquet", "normals.parquet", "feature_meta.json"]
S = {"status": "training_required", "detail": "artefacts not loaded"}


def load():
    S.clear()
    missing = [f for f in NEED if not (ART / f).exists()]
    if missing:
        S.update(status="training_required", detail=f"missing: {missing}")
        return
    try:
        S["bundle"] = joblib.load(ART / "model.joblib")
        S["metrics"] = json.load(open(ART / "metrics.json", encoding="utf-8"))
        S["panel"] = pd.read_parquet(ART / "panel_ui.parquet")
        S["normals"] = pd.read_parquet(ART / "normals.parquet")
        if needs_imd(S["bundle"]["features"]):  # model v3: IMD features need their own normals
            if not (ART / "imd_normals.parquet").exists():
                S.clear()
                S.update(status="training_required", detail="missing: ['imd_normals.parquet']")
                return
            S["imd_normals"] = pd.read_parquet(ART / "imd_normals.parquet")
        meta = json.load(open(ART / "feature_meta.json", encoding="utf-8"))
        # contract (08_export.py) writes a list of {name, unit, ...}; accept a dict keyed by name too
        S["meta"] = meta if isinstance(meta, list) else [{"name": k, **v} for k, v in meta.items()]
        S["meta_by_name"] = {m["name"]: m for m in S["meta"]}
        lost = [f for f in S["bundle"]["features"] if f not in S["panel"].columns]
        if lost:
            raise ValueError(f"panel_ui.parquet lacks model features: {lost}")
        demo = bool(S["metrics"].get("is_demo", False))
        S.update(status="demo" if demo else "trained", detail="", version=S["bundle"]["version"])
    except Exception as e:  # a broken file must never look like a trained model
        S.clear()
        S.update(status="error", detail=f"{type(e).__name__}: {e}")


def require_model():
    if S["status"] not in ("trained", "demo"):
        raise HTTPException(503, detail={"status": S["status"], "detail": S["detail"]})
