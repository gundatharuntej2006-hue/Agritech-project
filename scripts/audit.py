"""Step B6 - independent audit (Role B). Prints PASS/FAIL per check; exit code 1 blocks a release.

    py scripts/audit.py                    # audits artifacts/ (+ artifacts/insights/ if present)
    py scripts/audit.py artifacts_demo     # any folder with the same contract

Role B produced none of these numbers, so it recomputes the headline results from the raw
prediction files, checks structural guarantees, and checks Role C's insights against Role A's
LOYO predictions. Extend it whenever Role A or Role C adds a result.
On demo fixtures exactly the two "not demo" checks fail - that is intended.
"""
import json
import math
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.weather import needs_imd, recompute  # noqa: E402  (the simulator's own code path)

FILES = ["model.joblib", "metrics.json", "panel_ui.parquet", "test_predictions.parquet",
         "loyo_predictions.parquet", "normals.parquet", "feature_meta.json", "filter_log.json"]
FUNNEL = ["raw", "in_scope", "tonne_crops", "area_prod_present", "area_ge_min", "tails_trimmed",
          "matched_weather", "joined_weather", "series_ge_min_years"]
KEY = ["state", "district", "crop", "season", "crop_year"]
INS_FILES = ["insights.json", "scenarios.parquet", "vulnerability.csv", "response_curves.json", "drought.json"]
SCENARIOS = {"T+1", "T+2", "P-20", "P+20", "T+2,P-20"}


def close(a, b, tol=1e-6):
    return a is not None and b is not None and math.isclose(a, b, rel_tol=1e-9, abs_tol=tol)


def run(art, n_recompute=25):
    art, ins_dir = Path(art), Path(art) / "insights"
    res = []

    def check(name, ok, info=""):
        res.append((name, bool(ok), info))

    missing = [f for f in FILES if not (art / f).exists()]
    check("all Role A contract files present", not missing, ", ".join(missing))
    if missing:
        return res

    m = json.load(open(art / "metrics.json", encoding="utf-8"))
    t = pd.read_parquet(art / "test_predictions.parquet")
    lo = pd.read_parquet(art / "loyo_predictions.parquet")
    panel = pd.read_parquet(art / "panel_ui.parquet")
    flog = json.load(open(art / "filter_log.json", encoding="utf-8"))
    meta = json.load(open(art / "feature_meta.json", encoding="utf-8"))
    bundle = joblib.load(art / "model.joblib")
    normals = pd.read_parquet(art / "normals.parquet")
    imd_normals = None
    if needs_imd(bundle["features"]):  # model v3
        has = (art / "imd_normals.parquet").exists()
        check("imd_normals.parquet present (model uses IMD features)", has)
        imd_normals = pd.read_parquet(art / "imd_normals.parquet") if has else None
    T = m["test"]

    # ---- Role A: headline numbers recomputed from raw predictions ----------------------------
    check("metrics not demo", m.get("is_demo") is False, "demo fixtures must never be reported")
    check("model version = metrics version", bundle["version"] == m["version"],
          f"{bundle['version']} vs {m['version']}")
    te = m["years"]["train_end"]
    check(f"test years {te + 1}-{m['years']['end']}",
          t.crop_year.between(te + 1, m["years"]["end"]).all())
    check("test rows", len(t) == T["rows"], f"{len(t)} vs {T['rows']}")
    check("y_hat = y_trend*exp(a_hat)", np.allclose(t.y_hat, t.y_trend * np.exp(t.a_hat), rtol=1e-9, atol=1e-9))
    mb, mm = t.a.abs().mean(), (t.a - t.a_hat).abs().mean()
    check("mae_base", close(mb, T["mae_base"]))
    check("mae_model", close(mm, T["mae_model"]))
    check("skill = 1 - mae_model/mae_base", close(1 - mm / mb, T["skill"]), f"{1 - mm / mb:.6f} vs {T['skill']}")
    r2 = 1 - ((t.a - t.a_hat) ** 2).sum() / ((t.a - t.a.mean()) ** 2).sum()
    check("r2_anomaly", close(r2, T["r2_anomaly"]))
    ymt, ymm = (t.yield_t_ha - t.y_trend).abs().mean(), (t.yield_t_ha - t.y_hat).abs().mean()
    check("yield_mae_trend", close(ymt, T.get("yield_mae_trend")))
    check("yield_mae_model", close(ymm, T.get("yield_mae_model")))
    check("yield_gain", close(1 - ymm / ymt, T["yield_gain"]))
    lo_ci, hi_ci = T["skill_ci_district"]
    check("CI contains skill", lo_ci <= T["skill"] <= hi_ci, f"[{lo_ci:.4f}, {hi_ci:.4f}] vs {T['skill']:.4f}")
    for g in m.get("per_crop", []):
        d = t[t.crop == g["crop"]]
        sk = 1 - (d.a - d.a_hat).abs().sum() / d.a.abs().sum()
        check(f"per_crop skill {g['crop']}", len(d) == g["n"] and close(sk, g["skill"]))

    check("filter log has every funnel step", all(k in flog for k in FUNNEL), str([k for k in FUNNEL if k not in flog]))
    mono = True
    for log in (flog, m["data"]):  # the file and the copy the report reads
        v = [log[k] for k in FUNNEL if k in log]
        mono &= all(a >= b for a, b in zip(v, v[1:]))
    check("filter log never increases", mono)
    check("metrics.data = filter_log.json", m["data"] == flog)

    check("LOYO years 2002-end", lo.crop_year.between(2002, m["years"]["end"]).all())
    check("LOYO err columns consistent", np.allclose(lo.err_model, (lo.a - lo.a_hat).abs())
          and np.allclose(lo.err_base, lo.a.abs()))
    check("LOYO skill", close(1 - lo.err_model.sum() / lo.err_base.sum(), m["loyo"]["skill"]))

    # ---- structure: panel, model, feature metadata --------------------------------------------
    check("no duplicate panel keys", not panel.duplicated(KEY).any())
    feats = bundle["features"]
    meta_names = {d["name"] for d in meta} if isinstance(meta, list) else set(meta)
    weather = [f for f in feats if not f.endswith("_code")]
    check("feature_meta is a list (contract 08_export)", isinstance(meta, list))
    check("model features in panel_ui", set(feats) <= set(panel.columns), str(sorted(set(feats) - set(panel.columns))))
    check("feature_meta covers model features", set(weather) <= meta_names, str(sorted(set(weather) - meta_names)))
    j = t.merge(panel, on=KEY, how="left", suffixes=("", "_p"), indicator=True)
    check("every test row is in panel_ui", (j._merge == "both").all())
    check("test a / y_trend equal panel_ui", np.allclose(j.a, j.a_p) and np.allclose(j.y_trend, j.y_trend_p))
    again = bundle["model"].predict(j[feats].fillna(pd.Series(bundle["medians"])))
    check("model.joblib reproduces a_hat", np.allclose(again, j.a_hat, atol=1e-9))

    # simulator equality (guide A.11 / E.3): features recomputed from daily/ equal stored ones
    sample = panel.sample(min(n_recompute, len(panel)), random_state=0)
    worst, no_daily = 0.0, 0
    for r in sample.itertuples():
        f_path = art / "daily" / f"{r.point_id}.parquet"
        if not f_path.exists():
            no_daily += 1
            continue
        f = recompute(pd.read_parquet(f_path), r.lat, r.point_id, r.season, r.crop_year, normals, imd_normals)
        for k in weather:
            a, b = float(f.get(k, np.nan)), float(getattr(r, k))
            if np.isnan(a) != np.isnan(b):
                worst = np.inf
            elif not np.isnan(a):
                worst = max(worst, abs(a - b) / max(1.0, abs(b)))
    check("daily weather present for sampled rows", no_daily == 0, f"{no_daily} missing")
    check("simulator features equal stored features", worst < 1e-6, f"max rel. diff {worst:.2e}")

    # ---- Role C ---------------------------------------------------------------------------------
    if not (ins_dir / "insights.json").exists():
        res.append(("Role C checks", None, "SKIP - insights pending"))
        return res
    miss = [f for f in INS_FILES if not (ins_dir / f).exists()]
    check("all Role C files present", not miss, ", ".join(miss))
    if miss:
        return res
    ins = json.load(open(ins_dir / "insights.json", encoding="utf-8"))
    dr_json = json.load(open(ins_dir / "drought.json", encoding="utf-8"))
    vul = pd.read_csv(ins_dir / "vulnerability.csv")
    sc = pd.read_parquet(ins_dir / "scenarios.parquet")
    check("insights not demo", ins.get("is_demo") is False)
    check("insights built on current model", ins["model_version"] == bundle["version"],
          f"{ins['model_version']} vs {bundle['version']}")
    k = lo[lo.season == "Kharif"]
    dr = k[k.crop_year.isin(ins["drought"]["years"])]
    nm = k[~k.crop_year.isin(ins["drought"]["years"])]
    check("drought skill", close(1 - dr.err_model.sum() / dr.err_base.sum(), ins["drought"]["skill_drought"]))
    check("normal-year skill", close(1 - nm.err_model.sum() / nm.err_base.sum(), ins["drought"]["skill_normal"]))
    short = k[k.a <= -0.223]
    if len(short):
        check("shortfall hit rate", close(float((short.a_hat < 0).mean()), ins["drought"]["shortfall_hit_rate"]))
    check("insights.drought = drought.json", all(ins["drought"][x] == dr_json[x] for x in ins["drought"]))
    check("top_vulnerable = vulnerability.csv head",
          [d["district"] for d in ins["top_vulnerable"]] == vul.district.head(len(ins["top_vulnerable"])).tolist())
    check("vulnerability sorted most negative first", vul.impact_pct.is_monotonic_increasing)
    check("scenario impacts finite", np.isfinite(sc.impact_pct).all())
    check("scenario names", set(sc.scenario) == SCENARIOS and {s["name"] for s in ins["scenarios"]} == SCENARIOS)
    rel = {g["crop"] for g in m.get("per_crop", []) if g["ci"][0] is not None and g["ci"][0] > 0}
    check("reliable flag = per-crop CI above zero", (sc.reliable == sc.crop.isin(rel)).all())
    r = sc[sc.reliable]
    for s in ins["scenarios"]:
        med = r[r.scenario == s["name"]].impact_pct.median()
        check(f"median impact {s['name']}", close(float(med), s["median_impact_pct"]) if len(r) else s["median_impact_pct"] is None)
    check("out_of_range_share in [0, 1]", sc.out_of_range_share.between(0, 1).all())
    return res


def main(argv):
    folder = Path(argv[1]) if len(argv) > 1 else ROOT / "artifacts"
    res = run(folder)
    for name, ok, info in res:
        tag = "SKIP" if ok is None else "PASS" if ok else "FAIL"
        print(f"{tag} {name}" + (f"  ({info})" if info and ok is not True else ""))
    fails = sum(ok is False for _, ok, _ in res)
    print(f"\n{fails} failed, {sum(ok is True for _, ok, _ in res)} passed  [{folder}]")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
