# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .state import S, ART, load
from .routers import meta, history, research, insights
from . import simulate

app = FastAPI(title="Weather Impact API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["*"], allow_headers=["*"])
load()
for r in (meta.router, history.router, research.router, insights.router, simulate.router):
    app.include_router(r, prefix="/api")


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/model/status")
def status():
    ins = (ART / "insights" / "insights.json").exists()
    return {"status": S["status"], "detail": S["detail"], "version": S.get("version"),
            "insights": "ready" if ins else "pending"}
