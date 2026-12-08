"""Backend tests (guide B5). Run from the repo root:  py -m pytest"""
import json
import math

import joblib
import numpy as np
import pandas as pd

from backend.app import state
from backend.app.routers import insights
from core.model import GROUPS

MODEL_ENDPOINTS = ["/api/meta/options", "/api/meta/features", "/api/research/summary",
                   "/api/research/ablation", "/api/research/per-crop", "/api/research/importance",
                   "/api/research/spatial"]
INSIGHT_ENDPOINTS = ["/api/insights/summary", "/api/insights/vulnerability",
                     "/api/insights/scenarios?state_name=Karnataka&district=Mandya",
                     "/api/insights/curves?crop=Rice"]


# ---- system and the four model states --------------------------------------------------------
def test_health(demo):
    assert demo.get("/api/health").json() == {"ok": True}


def test_demo_status_is_labelled(demo):
    s = demo.get("/api/model/status").json()
    assert s["status"] == "demo" and s["version"].startswith("demo") and s["insights"] == "ready"


def test_training_required_returns_503(client_for, tmp_path, sel):
    c = client_for(tmp_path / "empty")
    s = c.get("/api/model/status").json()
    assert s["status"] == "training_required" and "model.joblib" in s["detail"]
    assert s["insights"] == "pending"
    for url in MODEL_ENDPOINTS:
        assert c.get(url).status_code == 503, url
    assert c.post("/api/simulate", json=sel).status_code == 503


def test_untrained_returns_503(demo, monkeypatch):  # guide B5
    monkeypatch.setitem(state.S, "status", "training_required")
    assert demo.get("/api/meta/options").status_code == 503


def test_error_state_on_corrupt_artefact(client_for, copy_of):
    d = copy_of()
    (d / "model.joblib").write_bytes(b"not a pickle")
    c = client_for(d)
    assert c.get("/api/model/status").json()["status"] == "error"
    assert c.get("/api/research/summary").status_code == 503
    assert c.get("/api/insights/summary").status_code == 404


def test_trained_state(client_for, copy_of):
    c = client_for(copy_of(edit=lambda m: m.update(is_demo=False)))
    assert c.get("/api/model/status").json()["status"] == "trained"


def test_reload_picks_up_new_artefacts(client_for, copy_of, tmp_path, monkeypatch):
    c = client_for(tmp_path / "empty")
    monkeypatch.setattr(state, "ART", copy_of())
    assert c.post("/api/model/reload").json()["status"] == "demo"


# ---- insights pending / stale ------------------------------------------------------------------
def test_insights_pending(demo, monkeypatch, tmp_path):  # guide B5
    monkeypatch.setattr(insights, "INS", tmp_path)
    r = demo.get("/api/insights/summary")
    assert r.status_code == 404 and r.json()["detail"]["status"] == "pending"
    assert demo.get("/api/model/status").json()["insights"] == "pending"


def test_stale_insights_are_not_served(client_for, copy_of):
    c = client_for(copy_of(edit_ins=lambda i: i.update(model_version="some-older-model")))
    assert c.get("/api/model/status").json()["insights"] == "pending"
    for url in INSIGHT_ENDPOINTS:
        r = c.get(url)
        assert r.status_code == 404 and "rerun insights" in r.json()["detail"]["detail"], url


# ---- selections, validation, simulator ---------------------------------------------------------
def test_unknown_selection_404(demo, sel):
    assert demo.post("/api/simulate", json={**sel, "district": "Nowhere"}).status_code == 404
    assert demo.get("/api/meta/districts", params={"state": "Atlantis"}).status_code == 404
    assert demo.get("/api/history/yield", params={**{k: sel[k] for k in ("state", "district", "season")},
                                                  "crop": "Banana"}).status_code == 404
    assert demo.get("/api/insights/curves", params={"crop": "Banana"}).status_code == 404


def test_invalid_input_422(demo, sel):
    assert demo.post("/api/simulate", json={"state": "X"}).status_code == 422
    assert demo.post("/api/simulate", json={**sel, "temp_delta_c": 4}).status_code == 422
    assert demo.post("/api/simulate", json={**sel, "rain_delta_pct": -60}).status_code == 422


def test_simulate_formula(demo, sel):  # guide B5
    r = demo.post("/api/simulate", json={**sel, "temp_delta_c": 1, "rain_delta_pct": -10}).json()
    assert math.isclose(r["y_hat"], r["y_trend"] * math.exp(r["a_hat"]), rel_tol=1e-9)
    assert r["is_demo"] is True and r["confidence"] in ("low", "normal")


def test_simulator_equals_model_on_stored_row(demo, demo_dir, sel):
    """Simulator equality (guide A.11, A+B): zero change reproduces the model on panel_ui."""
    r = demo.post("/api/simulate", json=sel).json()
    b = joblib.load(demo_dir / "model.joblib")
    p = pd.read_parquet(demo_dir / "panel_ui.parquet")
    row = p[(p.state == sel["state"]) & (p.district == sel["district"]) & (p.crop == sel["crop"])
            & (p.season == sel["season"]) & (p.crop_year == sel["year"])]
    expected = b["model"].predict(row[b["features"]].fillna(pd.Series(b["medians"])))[0]
    assert np.isclose(r["a_hat"], expected, atol=1e-9) and np.isclose(r["change_vs_observed_pct"], 0)
    assert np.isclose(r["actual"], row.yield_t_ha.iloc[0])


def test_demo_model_is_v3(demo_dir):
    """The demo uses the v3 contract: IMD + timing features, Shrunk model, IMD_* daily columns."""
    b = joblib.load(demo_dir / "model.joblib")
    assert any(f.startswith("imd_") for f in b["features"]) and hasattr(b["model"], "k")
    from core.model import FMON                       # same feature set as artifacts-v1.2
    assert set(FMON) <= set(b["features"])
    m = json.loads((demo_dir / "metrics.json").read_text(encoding="utf-8"))
    assert m["selection"]["feature_set"] == "id+v2+imd+monthly"
    assert all(v is not None for v in m["importance"].values())   # e.g. timing, cited in Ch. 5.1
    assert {"IMD_rain", "IMD_tmax", "IMD_tmin"} <= set(pd.read_parquet(demo_dir / "daily" / "0.parquet").columns)


def test_simulator_shifts_imd_columns(demo, sel):
    """A temperature shift must move the IMD features too (Atul's v3 heads-up)."""
    from backend.app.weather import recompute
    r = state.S["panel"].query("crop_year == @sel['year'] and district == @sel['district']").iloc[0]
    daily = pd.read_parquet(state.ART / "daily" / f"{r.point_id}.parquet")
    args = (daily, r.lat, r.point_id, sel["season"], sel["year"], state.S["normals"], state.S["imd_normals"])
    f0, f2 = recompute(*args), recompute(*args, dt=2, dp=-20)
    assert np.isclose(f2["imd_tmax"] - f0["imd_tmax"], 2) and np.isclose(f2["imd_tx_anom"] - f0["imd_tx_anom"], 2)
    assert np.isclose(f2["imd_p_tot"], 0.8 * f0["imd_p_tot"])


def test_missing_imd_normals_is_training_required(client_for, copy_of):
    art = copy_of()
    (art / "imd_normals.parquet").unlink()
    c = client_for(art)
    assert c.get("/api/model/status").json()["status"] == "training_required"
    assert c.get("/api/meta/options").status_code == 503


def test_simulate_low_confidence_outside_training_range(demo, sel, monkeypatch):
    monkeypatch.setitem(state.S["meta_by_name"], "t_mean", {"name": "t_mean", "min": -99, "max": -98})
    r = demo.post("/api/simulate", json=sel).json()
    if "t_mean" in state.S["bundle"]["features"]:
        assert r["confidence"] == "low" and "t_mean" in r["out_of_range"]


# ---- research and insights endpoints mirror their files ----------------------------------------
def test_research_mirrors_metrics(demo, demo_dir):
    m = json.loads((demo_dir / "metrics.json").read_text(encoding="utf-8"))
    s = demo.get("/api/research/summary").json()
    assert s["test"] == m["test"] and s["data"] == m["data"] and s["is_demo"] is True
    assert demo.get("/api/research/ablation").json() == {"ablation": m["ablation"], "experiment1": m["experiment1"]}
    assert demo.get("/api/research/per-crop").json() == {"per_crop": m["per_crop"], "per_season": m["per_season"]}
    assert demo.get("/api/research/importance").json() == m["importance"]
    assert demo.get("/api/research/spatial").json() == {"spatial": m["spatial"], "loyo": m["loyo"]}


def test_insights_mirror_files(demo, demo_dir):
    ins = demo_dir / "insights"
    assert demo.get("/api/insights/summary").json() == json.loads((ins / "insights.json").read_text(encoding="utf-8"))
    v = pd.read_csv(ins / "vulnerability.csv")
    assert [d["district"] for d in demo.get("/api/insights/vulnerability", params={"limit": 2}).json()] \
        == v.district.head(2).tolist()
    curves = json.loads((ins / "response_curves.json").read_text(encoding="utf-8"))
    crop = next(iter(curves))
    assert demo.get("/api/insights/curves", params={"crop": crop}).json() == curves[crop]
    sc = pd.read_parquet(ins / "scenarios.parquet")
    got = demo.get("/api/insights/scenarios", params={"state_name": "Karnataka", "district": "Mandya"}).json()
    assert len(got) == len(sc[(sc.state == "Karnataka") & (sc.district == "Mandya")])


# ---- contract: every endpoint's JSON keys (guide 4.x / B1) - so Role D's types never break ----
def test_contract_shapes(demo, sel):
    keys = lambda r: set(r.json())  # noqa: E731
    q3 = {k: sel[k] for k in ("state", "district", "season")}
    assert keys(demo.get("/api/model/status")) >= {"status", "detail", "version", "insights"}
    assert keys(demo.get("/api/meta/options")) >= {"states", "crops", "seasons", "years"}
    assert all(isinstance(y, int) for y in demo.get("/api/meta/options").json()["years"])
    assert isinstance(demo.get("/api/meta/districts", params={"state": sel["state"]}).json(), list)
    assert set(demo.get("/api/meta/features").json()[0]) == {"name", "unit", "group", "description", "min", "max"}
    hy = demo.get("/api/history/yield", params={**q3, "crop": sel["crop"]}).json()
    assert set(hy[0]) == {"crop_year", "yield_t_ha", "y_trend", "a"}
    assert keys(demo.get("/api/history/weather", params=q3)) == {"point_id", "years", "normals"}
    assert keys(demo.post("/api/simulate", json=sel)) >= {"y_trend", "y_hat", "a_hat", "actual", "confidence", "is_demo"}
    cc = demo.get("/api/compare/crops", params={**q3, "year": sel["year"]}).json()
    assert set(cc[0]) >= {"crop", "a", "a_hat", "skill", "ci"}
    assert keys(demo.get("/api/research/summary")) >= {"version", "is_demo", "data", "test"}
    assert keys(demo.get("/api/research/importance")) == set(GROUPS)  # v3 adds "timing"
    assert keys(demo.get("/api/insights/summary")) == {"version", "created", "is_demo", "model_version",
                                                         "baseline_years", "scenarios", "top_vulnerable",
                                                         "drought", "curves", "artifact_release"}
    assert set(demo.get("/api/insights/vulnerability").json()[0]) >= {"rank", "state", "district", "impact_pct", "main_crop"}
    assert keys(demo.get("/api/insights/curves", params={"crop": "Rice"})) >= {"t_max"}


def test_simulate_rejects_unknown_fields(demo, sel):
    r = demo.post("/api/simulate", json={**sel, "dt": 2})   # typo for temp_delta_c
    assert r.status_code == 422

