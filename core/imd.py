# core/imd.py -- reader for IMD gridded binary files (used by pipeline step A3b and tests)
import numpy as np

RAIN_GRID = (129, 135)   # 0.25 deg: lat 6.5..38.5, lon 66.5..100.0
TEMP_GRID = (31, 31)     # 1 deg:    lat 7.5..37.5, lon 67.5..97.5


def read_grid(path, ny, nx, missing):
    """IMD binary: little-endian float32, (day, lat, lon). Missing: rain -999 ("low"), temperature 99.9 ("high")."""
    a = np.fromfile(path, "<f4").reshape(-1, ny, nx).astype(float)
    a[(a <= -998) if missing == "low" else (a >= 99)] = np.nan
    return a
