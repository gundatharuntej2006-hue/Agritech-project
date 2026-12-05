"""Fixtures for the backend tests (Role B). Demo artefacts are generated once per test session
(quick mode, ridge only) so the tests never depend on files someone forgot to regenerate."""
import json
import shutil
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from backend.app import main, state  # noqa: E402
from backend.app.routers import insights  # noqa: E402


@pytest.fixture(scope="session")
def demo_dir(tmp_path_factory):
    from make_demo_artifacts import make
    return make(tmp_path_factory.mktemp("demo"), quick=True)


@pytest.fixture
def copy_of(tmp_path, demo_dir):
    """Writable copy of the demo artefacts; edit(metrics_dict) / edit_ins(insights_dict) optional."""
    def _copy(edit=None, edit_ins=None):
        dst = tmp_path / "art"
        shutil.copytree(demo_dir, dst)
        for fn, name in ((edit, "metrics.json"), (edit_ins, "insights/insights.json")):
            if fn:
                d = json.loads((dst / name).read_text(encoding="utf-8"))
                fn(d)
                (dst / name).write_text(json.dumps(d), encoding="utf-8")
        return dst
    return _copy


@pytest.fixture
def client_for(monkeypatch):
    """TestClient serving the artefacts in `path`."""
    monkeypatch.setattr(insights, "INS", None)

    def _mk(path):
        monkeypatch.setattr(state, "ART", Path(path))
        state.load()
        return TestClient(main.app)
    yield _mk
    state.S.clear()
    state.S.update(status="training_required", detail="artefacts not loaded")


@pytest.fixture
def demo(client_for, demo_dir):
    return client_for(demo_dir)


@pytest.fixture
def sel(demo_dir):
    """A real selection from the demo panel (Kharif rice, a hold-out year)."""
    import pandas as pd
    p = pd.read_parquet(demo_dir / "panel_ui.parquet")
    r = p[(p.crop == "Rice") & (p.season == "Kharif") & (p.crop_year == 2018)].iloc[0]
    return {"state": r.state, "district": r.district, "crop": r.crop, "season": r.season, "year": 2018}
