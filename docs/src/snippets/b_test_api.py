# tests/backend/test_api.py  (run with ARTIFACT_DIR pointing at artifacts_demo/)
import math, os
os.environ.setdefault("ARTIFACT_DIR", "artifacts_demo")
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app import state

c = TestClient(app)


def test_health():
    assert c.get("/api/health").json() == {"ok": True}


def test_demo_status_is_labelled():
    assert c.get("/api/model/status").json()["status"] == "demo"


def test_untrained_returns_503(monkeypatch):
    monkeypatch.setitem(state.S, "status", "training_required")
    assert c.get("/api/meta/options").status_code == 503


def test_simulate_formula():
    p = state.S["panel"].iloc[0]
    body = dict(state=p.state, district=p.district, crop=p.crop, season=p.season,
                year=int(p.crop_year), temp_delta_c=1, rain_delta_pct=-10)
    r = c.post("/api/simulate", json=body).json()
    assert math.isclose(r["y_hat"], r["y_trend"] * math.exp(r["a_hat"]), rel_tol=1e-9)


def test_invalid_input_422():
    assert c.post("/api/simulate", json={"state": "X"}).status_code == 422


def test_insights_pending(monkeypatch, tmp_path):
    from backend.app.routers import insights
    monkeypatch.setattr(insights, "INS", tmp_path)
    r = c.get("/api/insights/summary")
    assert r.status_code == 404 and r.json()["detail"]["status"] == "pending"
