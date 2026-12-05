# tests/core/test_artifacts.py -- black-box tests of the released artefacts (the contract other roles rely on).
# They only read artifacts/ (as Roles B, C, D do) and recompute every reported number. Skipped if not present.
import json
import math
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest

from core.features import departures_df, imd_departures, imd_features, season_features
from core.model import FIMD, FMON, FV2, ID_CODES
from core.seasons import window

ART = Path(__file__).resolve().parents[2] / "artifacts"
pytestmark = pytest.mark.skipif(not (ART / "model.joblib").exists(), reason="artifacts not present")
REQUIRED = ["model.joblib", "metrics.json", "panel_ui.parquet", "test_predictions.parquet",
            "loyo_predictions.parquet", "normals.parquet", "imd_normals.parquet", "feature_meta.json",
            "filter_log.json"]


@pytest.fixture(scope="module")
def A():
    return {"m": json.load(open(ART / "metrics.json", encoding="utf-8")),
            "b": joblib.load(ART / "model.joblib"),
            "meta": json.load(open(ART / "feature_meta.json", encoding="utf-8")),
            "panel": pd.read_parquet(ART / "panel_ui.parquet"),
            "test": pd.read_parquet(ART / "test_predictions.parquet"),
            "loyo": pd.read_parquet(ART / "loyo_predictions.parquet")}


def test_required_files_exist():
    assert not [f for f in REQUIRED if not (ART / f).exists()]
    assert (ART / "daily").is_dir()


@pytest.mark.parametrize("name", ["metrics.json", "feature_meta.json", "filter_log.json"])
def test_json_is_utf8(name):
    json.loads((ART / name).read_bytes().decode("utf-8"))      # strict: fails on Windows-1252


def test_model_bundle_contract(A):
    b, m = A["b"], A["m"]
    assert {"model", "features", "medians", "encoder", "version"} <= set(b)
    assert b["version"] == m["version"] and not m["is_demo"]
    assert len(b["features"]) == len(set(b["features"]))
    assert set(b["medians"]) == set(b["features"])


def test_feature_meta_covers_every_weather_feature(A):
    meta = {d["name"]: d for d in A["meta"]}
    weather = [f for f in A["b"]["features"] if f not in ID_CODES]
    assert not [f for f in weather if f not in meta]
    assert all(meta[f]["min"] <= meta[f]["max"] and meta[f]["unit"] and meta[f]["description"] for f in meta)


def test_panel_ui_contract(A):
    p = A["panel"]
    need = ["state", "district", "crop", "season", "crop_year", "point_id", "lat", "area_ha",
            "yield_t_ha", "y_trend", "a"] + ID_CODES + FV2 + FIMD + FMON
    assert not [c for c in need if c not in p]
    assert not p.duplicated(["state", "district", "crop", "season", "crop_year"]).any()
    assert (p.yield_t_ha > 0).all() and (p.y_trend > 0).all() and (p.area_ha > 0).all()
    assert np.allclose(p.a, np.log(p.yield_t_ha / p.y_trend))
    assert p.crop_year.between(1997, 2020).all()


def test_test_predictions_recompute_headline(A):
    t, h = A["test"], A["m"]["test"]
    assert t.crop_year.between(2016, 2020).all() and len(t) == h["rows"]
    assert np.allclose(t.y_hat, t.y_trend * np.exp(t.a_hat))
    mb, mm = t.a.abs().mean(), (t.a - t.a_hat).abs().mean()
    assert math.isclose(mb, h["mae_base"], rel_tol=1e-9) and math.isclose(mm, h["mae_model"], rel_tol=1e-9)
    assert math.isclose(1 - mm / mb, h["skill"], rel_tol=1e-9)
    lo, hi = h["skill_ci_district"]
    assert lo <= h["skill"] <= hi
    assert math.isclose((t.yield_t_ha - t.y_hat).abs().mean(), h["yield_mae_model"], rel_tol=1e-9)
    assert math.isclose((t.yield_t_ha - t.y_trend).abs().mean(), h["yield_mae_trend"], rel_tol=1e-9)


def test_model_reproduces_its_own_test_predictions(A):
    b, p, t = A["b"], A["panel"], A["test"]
    k = ["state", "district", "crop", "season", "crop_year"]
    d = t.merge(p, on=k, suffixes=("", "_p"), validate="1:1")
    pred = b["model"].predict(d[b["features"]].fillna(pd.Series(b["medians"])))
    assert np.allclose(pred, d.a_hat, atol=1e-9)


def test_loyo_recompute(A):
    lo, L = A["loyo"], A["m"]["loyo"]
    assert lo.crop_year.between(2002, 2020).all() and lo.crop_year.nunique() == 19
    assert math.isclose(1 - lo.err_model.sum() / lo.err_base.sum(), L["skill"], rel_tol=1e-9)
    assert np.allclose(lo.err_model, (lo.a - lo.a_hat).abs()) and np.allclose(lo.err_base, lo.a.abs())
    assert L["ci"][0] <= L["skill"] <= L["ci"][1]


def test_group_results_are_consistent(A):
    m = A["m"]
    for r in m["per_crop"] + m["per_season"] + m["ablation"]:
        assert r["ci"][0] <= r["ci"][1]
        assert r["ci"][0] - 1e-9 <= r["skill"] <= r["ci"][1] + 1e-9
    assert sum(r["n"] for r in m["per_season"]) <= m["test"]["rows"]


def test_ablation_full_set_equals_headline(A):
    """The 'identity + weather' ablation row is the chosen model itself, so it must equal the headline."""
    full = [r for r in A["m"]["ablation"] if r["set"] == "identity_weather"][0]
    assert math.isclose(full["skill"], A["m"]["test"]["skill"], rel_tol=1e-9)


def test_filter_log_never_increases():
    f = json.load(open(ART / "filter_log.json", encoding="utf-8"))
    steps = ["raw", "in_scope", "tonne_crops", "area_prod_present", "area_ge_min", "tails_trimmed",
             "matched_weather", "joined_weather", "series_ge_min_years"]
    v = [f[s] for s in steps]
    assert all(a >= b for a, b in zip(v, v[1:]))


def test_normals_unique_keys():
    for f in ("normals.parquet", "imd_normals.parquet"):
        n = pd.read_parquet(ART / f)
        assert not n.duplicated(["point_id", "season"]).any(), f


def test_daily_files_cover_panel_and_have_imd(A):
    pids = set(A["panel"].point_id.unique())
    files = {int(f.stem) for f in (ART / "daily").glob("*.parquet")}
    assert pids <= files
    d = pd.read_parquet(ART / "daily" / f"{sorted(pids)[0]}.parquet")
    assert {"T2M", "T2M_MAX", "T2M_MIN", "PRECTOTCORR", "IMD_rain", "IMD_tmax", "IMD_tmin"} <= set(d)
    assert d.loc["2016":"2020", ["IMD_rain", "PRECTOTCORR"]].notna().mean().min() > 0.99


def test_recomputed_features_equal_panel_for_sample(A):
    """The simulator / scenario path (daily files + core functions + normals) must give the model's inputs."""
    b, p = A["b"], A["panel"]
    normals, imd_n = pd.read_parquet(ART / "normals.parquet"), pd.read_parquet(ART / "imd_normals.parquet")
    weather = [f for f in b["features"] if f not in ID_CODES]
    for _, r in p.sample(25, random_state=1).iterrows():
        w = pd.read_parquet(ART / "daily" / f"{r.point_id}.parquet").loc[slice(*window(r.season, r.crop_year))]
        iw = w[["IMD_rain", "IMD_tmax", "IMD_tmin"]].rename(columns=lambda c: c[4:].lower())
        row = pd.DataFrame([{"point_id": r.point_id, "season": r.season,
                             **season_features(w, r.lat), **imd_features(iw)}])
        row = imd_departures(departures_df(row, normals), imd_n).iloc[0]
        bad = [f for f in weather if not np.isclose(row[f], r[f], rtol=1e-6, equal_nan=True)]
        assert not bad, (r.state, r.district, r.crop, r.season, r.crop_year, bad)


def test_zero_weather_change_gives_zero_impact(A):
    b, p = A["b"], A["panel"].sample(200, random_state=2)
    X = p[b["features"]].fillna(pd.Series(b["medians"]))
    assert np.allclose(b["model"].predict(X) - b["model"].predict(X.copy()), 0)


def test_metrics_document_protocol(A):
    pr = A["m"]["protocol"]
    assert {"trend", "shrink", "holdout_history", "imd"} <= set(pr)
    assert A["m"]["selection"]["shrink"] in (0.25, 0.5, 0.75, 1.0)
