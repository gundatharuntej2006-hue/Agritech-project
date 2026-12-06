import numpy as np
import pandas as pd

from core.features import compute_normals
from core.model import add_trend, cv_table

TE = 2015


def toy_panel(seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for s in range(6):
        for y in range(1997, 2021):
            rows.append({"series_id": f"s{s}", "point_id": s, "season": "Kharif", "crop_year": y,
                         "yield_t_ha": 1 + 0.02 * (y - 1997) + rng.normal(0, 0.1),
                         "p_tot": rng.gamma(5, 100), "t_mean": rng.normal(27, 1),
                         "gdd": rng.normal(2500, 100), "wb": rng.normal(0, 50), "gwet": 0.5})
    return pd.DataFrame(rows)


def tamper(df):
    df = df.copy()
    late = df.crop_year > TE
    for c in ["yield_t_ha", "p_tot", "t_mean", "gdd", "wb"]:
        df.loc[late, c] *= 3
    return df


def test_future_data_does_not_change_training_targets():
    a, b = add_trend(toy_panel()), add_trend(tamper(toy_panel()))
    ta, tb = a[a.crop_year <= TE], b[b.crop_year <= TE]
    pd.testing.assert_series_equal(ta.y_trend, tb.y_trend)
    pd.testing.assert_series_equal(ta.a, tb.a)


def test_future_weather_does_not_change_normals():
    a, b = toy_panel(), tamper(toy_panel())
    pd.testing.assert_frame_equal(compute_normals(a, a.crop_year <= TE),
                                  compute_normals(b, b.crop_year <= TE))


def test_future_data_does_not_change_model_choice():
    def cv(df):
        p = add_trend(df).dropna(subset=["y_trend"])
        return cv_table(p[p.crop_year <= TE], candidates=["ridge"],
                        feature_sets={"w": ["p_tot", "t_mean", "gdd"]})
    assert cv(toy_panel()) == cv(tamper(toy_panel()))
