# scripts/audit.py -- recomputes reported numbers from raw predictions; prints PASS/FAIL per check
import json, math, sys
from pathlib import Path
import joblib, pandas as pd

ART = Path("artifacts"); INS = ART / "insights"
m = json.load(open(ART / "metrics.json", encoding="utf-8"))
fails = 0


def check(name, ok):
    global fails
    print(("PASS " if ok else "FAIL ") + name); fails += not ok


close = lambda a, b, tol=1e-6: a is not None and b is not None and math.isclose(a, b, abs_tol=tol)

# --- Role A ---
t = pd.read_parquet(ART / "test_predictions.parquet")
check("not demo", m.get("is_demo") is False)
check("test years 2016-2020", t.crop_year.between(2016, 2020).all())
check("y_hat = y_trend*exp(a_hat)", ((t.y_hat - t.y_trend * t.a_hat.map(math.exp)).abs() < 1e-6).all())
mb, mm = t.a.abs().mean(), (t.a - t.a_hat).abs().mean()
check("mae_base", close(mb, m["test"]["mae_base"]))
check("mae_model", close(mm, m["test"]["mae_model"]))
check("skill = 1 - mae_model/mae_base", close(1 - mm / mb, m["test"]["skill"]))
lo, hi = m["test"]["skill_ci_district"]
check("CI contains skill", lo <= m["test"]["skill"] <= hi)
f = json.load(open(ART / "filter_log.json"))
v = [x for x in f.values() if isinstance(x, (int, float))]
check("filter log never increases", all(a >= b for a, b in zip(v, v[1:])))
check("test rows", len(t) == m["test"]["rows"])
lo_ = pd.read_parquet(ART / "loyo_predictions.parquet")
check("LOYO skill", close(1 - lo_.err_model.sum() / lo_.err_base.sum(), m["loyo"]["skill"]))

# --- Role C ---
if (INS / "insights.json").exists():
    ins = json.load(open(INS / "insights.json", encoding="utf-8"))
    check("insights not demo", ins.get("is_demo") is False)
    check("insights built on current model",
          ins["model_version"] == joblib.load(ART / "model.joblib")["version"])
    k = lo_[lo_.season == "Kharif"]
    dr = k[k.crop_year.isin(ins["drought"]["years"])]
    check("drought skill", close(1 - dr.err_model.sum() / dr.err_base.sum(), ins["drought"]["skill_drought"]))
    vul = pd.read_csv(INS / "vulnerability.csv")
    check("top_vulnerable = vulnerability.csv head",
          [d["district"] for d in ins["top_vulnerable"]] == vul.district.head(len(ins["top_vulnerable"])).tolist())
    sc = pd.read_parquet(INS / "scenarios.parquet")
    check("scenario impacts finite", sc.impact_pct.map(math.isfinite).all())
else:
    print("SKIP Role C checks (insights pending)")
sys.exit(1 if fails else 0)
