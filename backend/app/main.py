"""Weather Impact API (Role B). From the repo root:

    $env:ARTIFACT_DIR="artifacts_demo"; py -m uvicorn backend.app.main:app --reload
    -> http://localhost:8000/docs
"""
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import simulate, state
from .routers import compare, history, insights, meta, research
from .state import S, load

app = FastAPI(title="Weather Impact API", version="1.0.0",
              description="Serves Role A's artefacts and Role C's insights. Never computes a "
                          "reported number; every value comes from artifacts/.")
app.add_middleware(CORSMiddleware,
                   allow_origins=os.environ.get("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(","),
                   allow_methods=["*"], allow_headers=["*"])
load()
for r in (meta.router, history.router, compare.router, research.router, insights.router, simulate.router):
    app.include_router(r, prefix="/api")


@app.get("/api/health", tags=["system"])
def health():
    return {"ok": True}


@app.get("/api/model/status", tags=["system"])
def status():
    ins_ok, ins_detail = insights.readiness()
    return {"status": S["status"], "detail": S["detail"], "version": S.get("version"),
            "insights": "ready" if ins_ok else "pending", "insights_detail": ins_detail}


@app.post("/api/model/reload", tags=["system"])
def reload():
    """Re-read the artefacts after Role A / Role C deliver, without restarting the server."""
    state.load()
    return status()
