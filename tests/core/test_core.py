import numpy as np
import pandas as pd
import pytest

from core.features import edd, et0_fao56, season_features
from core.seasons import window

T = pd.Timestamp


def test_rabi_window():
    assert window("Rabi", 2020) == (T("2020-11-01"), T("2021-03-31"))


def test_kharif_and_winter_windows():
    assert window("Kharif", 2010) == (T("2010-06-01"), T("2010-10-31"))
    assert window("Winter", 2010) == (T("2010-10-01"), T("2011-01-31"))


def test_extreme_degree_days():
    assert edd(40, 32) == pytest.approx(6.0)
    assert edd(28, 20) == pytest.approx(0.0)
    assert edd(35, 25) == pytest.approx(5 / np.pi)


def test_fao56_example_18():
    # Brussels, 6 July: lat 50.8 N, z 100 m, Tmax 21.5, Tmin 12.3, u2 2.078 m/s,
    # Rs 22.07 MJ/m2/day, ea 1.409 kPa (-> mean RH = ea/es). FAO answer: 3.9 mm/day
    es = (0.6108 * np.exp(17.27 * 21.5 / 258.8) + 0.6108 * np.exp(17.27 * 12.3 / 249.6)) / 2
    et0 = et0_fao56(16.9, 21.5, 12.3, 100 * 1.409 / es, 2.078, 22.07, 50.8, 187, z=100)
    assert et0 == pytest.approx(3.9, abs=0.1)


def test_dry_spell():
    days = pd.date_range("2010-06-01", periods=60)
    p = np.full(60, 5.0)
    p[20:32] = 0.0  # 12 dry days inside a wet window
    w = pd.DataFrame({"T2M": 25.0, "T2M_MAX": 30.0, "T2M_MIN": 20.0, "PRECTOTCORR": p,
                      "RH2M": 70.0, "WS2M": 2.0, "ALLSKY_SFC_SW_DWN": 18.0}, index=days)
    assert season_features(w, 15.0)["d_max"] == 12


def test_join_cardinality_raises_on_duplicate_weather_key():
    crops = pd.DataFrame({"point_id": [1], "season": ["Kharif"], "crop_year": [2010]})
    feats = pd.DataFrame({"point_id": [1, 1], "season": ["Kharif"] * 2, "crop_year": [2010] * 2})
    with pytest.raises(pd.errors.MergeError):
        crops.merge(feats, on=["point_id", "season", "crop_year"], validate="m:1")
