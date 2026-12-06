# insights/03_response_curves.py -- partial dependence per crop, as % yield effect
import json
from pathlib import Path
import joblib, numpy as np, pandas as pd
from sklearn.inspection import partial_dependence

ART = Path("artifacts"); OUT = ART / "insights"
FEATURES = ["t_max", "edd30", "p_tot", "d_max", "n_heat", "wb"]   # agree the list with Role A
b = joblib.load(ART / "model.joblib"); feats = b["features"]; med = pd.Series(b["medians"])
panel = pd.read_parquet(ART / "panel_ui.parquet")
crops = panel.crop.value_counts().head(8).index            # largest crops by rows

res = {}
for crop in crops:
    X = panel.loc[panel.crop == crop, feats].fillna(med)
    X = X.sample(min(len(X), 3000), random_state=42)
    res[crop] = {}
    for f in [f for f in FEATURES if f in feats]:
        lo, hi = X[f].quantile([0.05, 0.95])
        grid = np.linspace(lo, hi, 25)
        pd_ = partial_dependence(b["model"], X, [feats.index(f)], custom_values={feats.index(f): grid},
                                 kind="average")
        y = pd_["average"][0]
        res[crop][f] = {"x": grid.round(3).tolist(),
                        "effect_pct": (100 * (np.exp(y - y.mean()) - 1)).round(2).tolist()}
json.dump(res, open(OUT / "response_curves.json", "w"), indent=1)
print("curves for", list(res))
