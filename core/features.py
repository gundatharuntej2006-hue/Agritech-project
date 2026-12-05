# core/features.py -- shared by the pipeline (Role A) and the API simulator (Role B)
import numpy as np


def svp(T):  # saturation vapour pressure, kPa
    return 0.6108 * np.exp(17.27 * T / (T + 237.3))


def edd(tmax, tmin, base=30.0):  # single-sine degree days above `base`
    tmax, tmin = np.asarray(tmax, float), np.asarray(tmin, float)
    M, A = (tmax + tmin) / 2, (tmax - tmin) / 2
    theta = np.arcsin(np.clip((base - M) / np.where(A > 0, A, 1e-9), -1, 1))
    part = ((M - base) * (np.pi / 2 - theta) + A * np.cos(theta)) / np.pi
    return np.where(tmin >= base, M - base, np.where(tmax <= base, 0.0, part))


def et0_fao56(t, tmax, tmin, rh, u2, rs, lat_deg, doy, z=0.0):
    """FAO-56 Penman-Monteith reference ET (mm/day). rs in MJ m-2 day-1."""
    gamma = 0.000665 * 101.3 * ((293 - 0.0065 * z) / 293) ** 5.26
    es = (svp(tmax) + svp(tmin)) / 2
    ea = rh / 100 * es
    delta = 4098 * svp(t) / (t + 237.3) ** 2
    phi = np.radians(lat_deg)
    dr = 1 + 0.033 * np.cos(2 * np.pi * doy / 365)
    dec = 0.409 * np.sin(2 * np.pi * doy / 365 - 1.39)
    ws = np.arccos(np.clip(-np.tan(phi) * np.tan(dec), -1, 1))
    ra = 24 * 60 / np.pi * 0.0820 * dr * (ws * np.sin(phi) * np.sin(dec)
                                         + np.cos(phi) * np.cos(dec) * np.sin(ws))
    rso = (0.75 + 2e-5 * z) * ra
    rnl = (4.903e-9 * ((tmax + 273.16) ** 4 + (tmin + 273.16) ** 4) / 2
           * (0.34 - 0.14 * np.sqrt(ea)) * (1.35 * np.clip(rs / rso, 0.3, 1.0) - 0.35))
    rn = 0.77 * rs - rnl
    return (0.408 * delta * rn + gamma * 900 / (t + 273) * u2 * (es - ea)) \
        / (delta + gamma * (1 + 0.34 * u2))


def season_features(w, lat):
    """w: daily DataFrame (POWER columns) already sliced to one season window."""
    t, tx, tn, p = w.T2M, w.T2M_MAX, w.T2M_MIN, w.PRECTOTCORR
    dry = (p < 1).astype(int)
    dry_run = dry.groupby((dry != dry.shift()).cumsum()).cumsum()  # length of dry spells
    monthly = p.resample("MS").sum()
    et0 = et0_fao56(t, tx, tn, w.RH2M, w.WS2M, w.ALLSKY_SFC_SW_DWN, lat, w.index.dayofyear)
    return {
        "t_mean": t.mean(), "t_max": tx.mean(), "t_min": tn.mean(),
        "t_p95_max": tx.quantile(0.95), "dtr": (tx - tn).mean(),
        "p_tot": p.sum(), "n_rain": int((p >= 1).sum()), "n_heavy": int((p >= 50).sum()),
        "d_max": int(dry_run.max()),
        "cv_p": float(monthly.std() / monthly.mean()) if monthly.mean() > 0 else 0.0,
        "gdd": float((t.clip(upper=30) - 10).clip(lower=0).sum()),
        "n_heat": int((tx > 35).sum()), "n_cold": int((tn < 10).sum()),
        "rh": w.RH2M.mean(), "ws": w.WS2M.mean(), "srad": w.ALLSKY_SFC_SW_DWN.mean(),
        # extensions (v2)
        "edd30": float(edd(tx.values, tn.values).sum()),
        "et0": float(np.nansum(et0)), "wb": float(p.sum() - np.nansum(et0)),
        "gwet": w.GWETROOT.mean() if "GWETROOT" in w else np.nan}


def add_departures(f, normals, point_id, season):
    """Same formulas as pipeline step A4; normals come from training years only."""
    n = normals[(normals.point_id == point_id) & (normals.season == season)].iloc[0]
    f = dict(f)
    f["p_anom"] = 100 * (f["p_tot"] - n.mu_p_tot) / n.mu_p_tot if n.mu_p_tot > 0 else np.nan
    f["t_anom"] = f["t_mean"] - n.mu_t_mean
    f["gdd_anom"] = 100 * (f["gdd"] - n.mu_gdd) / n.mu_gdd if n.mu_gdd > 0 else np.nan
    f["wb_anom"] = f["wb"] - n.mu_wb
    f["gwet_anom"] = f["gwet"] - n.mu_gwet
    return f


NORM = ["p_tot", "t_mean", "gdd", "wb", "gwet"]


def compute_normals(feats, keep):
    """Climate normals (mu_*) per point and season, from the rows where `keep` is True."""
    return (feats[keep].groupby(["point_id", "season"])[NORM]
            .mean().add_prefix("mu_").reset_index())


def departures_df(df, mu):
    """Table version of add_departures: (re)attach normals `mu` and recompute departures."""
    df = df.drop(columns=[c for c in df if c.startswith("mu_")])
    df = df.merge(mu, on=["point_id", "season"], how="left", validate="m:1")
    df["p_anom"] = 100 * (df.p_tot - df.mu_p_tot) / df.mu_p_tot.where(df.mu_p_tot > 0)
    df["t_anom"] = df.t_mean - df.mu_t_mean
    df["gdd_anom"] = 100 * (df.gdd - df.mu_gdd) / df.mu_gdd.where(df.mu_gdd > 0)
    df["wb_anom"] = df.wb - df.mu_wb
    df["gwet_anom"] = df.gwet - df.mu_gwet
    return df


# ---- IMD gridded data (district-area averages, step A3b): rain 0.25 deg, Tmax/Tmin 1 deg
IMD_MONTHS = 5  # monthly timing features for the first 5 months of a season window


def imd_features(w):
    """w: daily DataFrame with columns rain, tmax, tmin, sliced to one season window.
    IMD definitions: rainy day >= 2.5 mm, heavy rain >= 64.5 mm."""
    p, tx, tn = w.rain, w.tmax, w.tmin
    dry = (p < 2.5).astype(int)
    dry_run = dry.groupby((dry != dry.shift()).cumsum()).cumsum()
    mp, mt = p.resample("MS").sum(), tx.resample("MS").mean()
    f = {"imd_p_tot": float(p.sum()), "imd_n_rain": int((p >= 2.5).sum()),
         "imd_n_heavy": int((p >= 64.5).sum()), "imd_d_max": int(dry_run.max()),
         "imd_cv_p": float(mp.std() / mp.mean()) if mp.mean() > 0 else 0.0,
         "imd_tmax": float(tx.mean()), "imd_tmin": float(tn.mean()),
         "imd_edd30": float(edd(tx.values, tn.values).sum()), "imd_n_heat": int((tx > 35).sum())}
    for k in range(IMD_MONTHS):
        f[f"imd_p_m{k + 1}"] = float(mp.iloc[k]) if k < len(mp) else np.nan
        f[f"imd_tx_m{k + 1}"] = float(mt.iloc[k]) if k < len(mt) else np.nan
    return f


IMD_NORM = ["imd_p_tot", "imd_tmax"] + [f"imd_p_m{k + 1}" for k in range(IMD_MONTHS)] + \
           [f"imd_tx_m{k + 1}" for k in range(IMD_MONTHS)]


def imd_departures(df, mu):
    """Attach IMD normals (mu_imd_*, training years only) and compute departures."""
    df = df.drop(columns=[c for c in df if c.startswith("mu_imd_")])
    df = df.merge(mu, on=["point_id", "season"], how="left", validate="m:1")
    df["imd_p_anom"] = 100 * (df.imd_p_tot - df.mu_imd_p_tot) / df.mu_imd_p_tot.where(df.mu_imd_p_tot > 0)
    df["imd_tx_anom"] = df.imd_tmax - df.mu_imd_tmax
    for k in range(1, IMD_MONTHS + 1):
        mp = df[f"mu_imd_p_m{k}"]
        df[f"imd_p_m{k}_anom"] = (df[f"imd_p_m{k}"] - mp) / (mp + 10)   # +10 mm: stable in dry months
        df[f"imd_tx_m{k}_anom"] = df[f"imd_tx_m{k}"] - df[f"mu_imd_tx_m{k}"]
    return df
