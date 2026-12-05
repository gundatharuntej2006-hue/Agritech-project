# insights/05_summary.py -- the one file the API, UI, figures, audit and report read
import json
from datetime import datetime, timezone
from pathlib import Path
import joblib, pandas as pd

ART = Path("artifacts"); OUT = ART / "insights"
SPEC = {"T+1": (1, 0), "T+2": (2, 0), "P-20": (0, -20), "P+20": (0, 20), "T+2,P-20": (2, -20)}
s = pd.read_parquet(OUT / "scenarios.parquet")
v = pd.read_csv(OUT / "vulnerability.csv")
dr = json.load(open(OUT / "drought.json"))
cv = json.load(open(OUT / "response_curves.json"))

r = s[s.reliable]
ins = {"version": "1.0.0", "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
       "is_demo": False, "model_version": joblib.load(ART / "model.joblib")["version"],
       "baseline_years": [2011, 2020],
       "scenarios": [{"name": n, "temp_delta_c": t, "rain_delta_pct": p,
                      "median_impact_pct": float(r[r.scenario == n].impact_pct.median()),
                      "share_out_of_range": float(r[r.scenario == n].out_of_range_share.mean())}
                     for n, (t, p) in SPEC.items()],
       "top_vulnerable": v.head(10)[["state", "district", "impact_pct", "main_crop"]].to_dict("records"),
       "drought": {k: dr[k] for k in ("years", "skill_drought", "ci_drought", "skill_normal",
                                      "ci_normal", "shortfall_hit_rate")},
       "curves": {"crops": list(cv), "features": sorted({f for c in cv.values() for f in c})}}
json.dump(ins, open(OUT / "insights.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print(json.dumps(ins["scenarios"], indent=1))
