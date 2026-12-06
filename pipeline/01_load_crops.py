# pipeline/01_load_crops.py  -- A1: clean the DES crop CSV, log every filter step
import json

import pandas as pd
import yaml

cfg = yaml.safe_load(open("config/config.yaml"))
KEY = ["state", "district", "season", "crop", "crop_year"]

df = pd.read_csv("data/raw/crop_production.csv")
df = df.rename(columns=cfg["crop_columns"])[list(cfg["crop_columns"].values())]
for c in ["state", "district", "season", "crop"]:
    df[c] = df[c].astype(str).str.strip().str.title()
df["state"] = df.state.replace(cfg["state_aliases"])  # Orissa -> Odisha etc., once, here
df["crop_year"] = df["crop_year"].astype(str).str[:4].astype(int)  # "2015-16" -> 2015
for c in ["area_ha", "production_t"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")  # "=" or blanks in some versions -> NaN
log = {"raw": len(df)}

Y = cfg["years"]                                              # in scope: real seasons, 1997-2020
df = df[df.season.isin(cfg["valid_seasons"]) & df.crop_year.between(Y["start"], Y["end"])]
log["in_scope"] = len(df)
df = df[~df.crop.isin(cfg["non_tonne_crops"])]               # belt and braces:
if "production_unit" in df:                                  # unit column, as guide A1 advises
    df = df[df.production_unit.astype(str).str.strip() == cfg["tonne_unit"]]
log["tonne_crops"] = len(df)
df = df.dropna(subset=["area_ha", "production_t"])
df = df[df.production_t > 0];                                log["area_prod_present"] = len(df)
df = df.groupby(KEY, as_index=False)[["area_ha", "production_t"]].sum()  # merge duplicates
df = df[df.area_ha >= cfg["filters"]["min_area_ha"]];        log["area_ge_min"] = len(df)
df["yield_t_ha"] = df.production_t / df.area_ha
q = cfg["filters"]["tail_pct"] / 100
lo = df.groupby("crop").yield_t_ha.transform(lambda s: s.quantile(q))
hi = df.groupby("crop").yield_t_ha.transform(lambda s: s.quantile(1 - q))
df = df[(df.yield_t_ha > lo) & (df.yield_t_ha < hi)];        log["tails_trimmed"] = len(df)

df.to_parquet("data/interim/crops_clean.parquet", index=False)
json.dump(log, open("data/interim/filter_log_crops.json", "w", encoding="utf-8"), indent=2)
print(json.dumps(log, indent=2))
