# core/seasons.py -- crop year Y => weather window (VERIFY Rabi offset, see step A4.3)
import pandas as pd

SEASONS = {               # season: (start month in year Y, length in months)
    "Kharif": (6, 5),     # Jun-Oct Y
    "Rabi": (11, 5),      # Nov Y - Mar Y+1
    "Summer": (3, 4),     # Mar-Jun Y
    "Autumn": (9, 4),     # Sep-Dec Y
    "Winter": (10, 4),    # Oct Y - Jan Y+1
    "Whole Year": (6, 12)}  # Jun Y - May Y+1 (assumption: document it)


def window(season, Y):
    m, n = SEASONS[season]
    start = pd.Timestamp(Y, m, 1)
    return start, start + pd.DateOffset(months=n) - pd.Timedelta(days=1)
