# insights/04_drought.py -- does the model see real droughts? (Kharif, leave-one-year-out rows)
import json, sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.model import skill, boot_skill

ART = Path("artifacts"); OUT = ART / "insights"
DROUGHT = [2002, 2009, 2014, 2015]             # IMD all-India monsoon drought years
lo = pd.read_parquet(ART / "loyo_predictions.parquet")
k = lo[lo.season == "Kharif"].copy()
k["drought"] = k.crop_year.isin(DROUGHT)
dr, nm = k[k.drought], k[~k.drought]

short = k[k.a <= -0.223]                      # yield at least 20% below trend: ln(0.8) = -0.223
res = {"years": DROUGHT,
       "skill_drought": skill(dr), "ci_drought": boot_skill(dr, by="crop_year"),
       "skill_normal": skill(nm), "ci_normal": boot_skill(nm, by="crop_year"),
       "shortfall_rows": len(short), "shortfall_hit_rate": float((short.a_hat < 0).mean()),
       "per_year": [{"year": int(y), "n": len(g), "skill": skill(g), "mean_a": float(g.a.mean())}
                    for y, g in k.groupby("crop_year")],
       "per_crop": [{"crop": c, "n": len(g), "skill": skill(g)}
                    for c, g in dr.groupby("crop") if len(g) >= 100]}
json.dump(res, open(OUT / "drought.json", "w"), indent=1)
print({k_: v for k_, v in res.items() if k_ not in ("per_year", "per_crop")})
