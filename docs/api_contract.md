# API contract (guide step B1, v2.1) - frozen at M1

Owner: Role B (Tharun). Change an endpoint only together with Role D (Kunal), and bump the version.
Live docs: `http://localhost:8000/docs`. Base path `/api`.

## Model states (`GET /api/model/status`)

| status | meaning | endpoints 3-14 |
|---|---|---|
| `trained` | real artefacts (`metrics.json` `"is_demo": false`) | 200 |
| `demo` | fixtures from `scripts/make_demo_artifacts.py`; UI must show the banner | 200 |
| `training_required` | an artefact is missing (`detail` lists which) | **503** |
| `error` | an artefact failed to load (`detail` has the error) | **503** |

`insights` is `"ready"` only when `artifacts/insights/insights.json` exists **and** its
`model_version` equals the loaded model's version. Otherwise `"pending"` (reason in
`insights_detail`), and endpoints 15-18 return **404** `{"detail": {"status": "pending", "detail": "..."}}`.
The UI shows "Climate insights pending".

## Endpoints

| # | Method and path | Input | Returns | Used by page |
|---|---|---|---|---|
| 1 | GET `/api/health` | - | `{"ok": true}` | all |
| 2 | GET `/api/model/status` | - | `status, detail, version, insights, insights_detail` | all (banner) |
| 3 | GET `/api/meta/options` | optional `state`, `district` | `states[], crops[], seasons[], years[] (int), train_end` | all selectors |
| 4 | GET `/api/meta/districts` | `state` | `string[]` | selectors |
| 5 | GET `/api/meta/features` | - | feature_meta.json: `[{name, unit, group, description, min, max}]` | Explorer, Methodology |
| 6 | GET `/api/history/yield` | `state, district, crop, season` | `[{crop_year, yield_t_ha, y_trend, a}]` | Overview, Explorer |
| 7 | GET `/api/history/weather` | `state, district, season` | `{point_id, years: [{crop_year, <feature>...}], normals: {p_tot, t_mean, gdd, wb, gwet, + imd_* since v3}}` | Climate Explorer |
| 8 | POST `/api/simulate` | `{state, district, crop, season, year, temp_delta_c ∈ [-3,3], rain_delta_pct ∈ [-50,50]}` | `{y_trend, y_hat, a_hat, actual, confidence: "low"\|"normal", is_demo}` + extras `a_hat_observed, y_hat_observed, change_vs_observed_pct, out_of_range[], crop_reliable` | Simulator |
| 9 | GET `/api/compare/crops` | `state, district, season, year` | `[{crop, yield_t_ha, y_trend, a, a_hat, y_hat, skill, ci, reliable}]` | Crop Comparison |
| 10 | GET `/api/research/summary` | - | `{version, created, is_demo, years, data (funnel), selection, test}` | Overview, Research Lab |
| 11 | GET `/api/research/ablation` | - | `{ablation[], experiment1}` | Research Lab |
| 12 | GET `/api/research/per-crop` | - | `{per_crop[], per_season[]}` each `{crop\|season, n, skill, ci}` | Research Lab, Comparison |
| 13 | GET `/api/research/importance` | - | `{heat, water, thermal_time, cold, soil, atmosphere, timing}` (groups of `core.model.GROUPS`; `timing` since v3) | Research Lab |
| 14 | GET `/api/research/spatial` | - | `{spatial: {district, district_subsampled, state}, loyo: {skill, ci, per_year[]}}` | Research Lab |
| 15 | GET `/api/insights/summary` | - | insights.json (section 4.4; plus `artifact_release`, the Role A tag it was built on) | Overview, Climate Risk |
| 16 | GET `/api/insights/scenarios` | `state_name, district` | `[{state, district, crop, season, scenario, impact_pct, years, out_of_range_share, area_ha, reliable}]` | Simulator, Climate Risk |
| 17 | GET `/api/insights/vulnerability` | `limit` (default 50) | `[{rank, state, district, impact_pct, n_crops, main_crop, out_of_range_share}]` | Climate Risk |
| 18 | GET `/api/insights/curves` | `crop` | `{<feature>: {x[], effect_pct[]}}` | Crop Comparison |
| extra | POST `/api/model/reload` | - | same as 2, after re-reading the artefacts | ops |

Errors: 404 = no data for the selection; 422 = invalid input (FastAPI validation); 503 = model not available.
Numbers are never computed by the API except the model prediction in 8 and 9 (same `core/` functions as training).

## Differences from the guide listing (agreed with Role D)

- 9 returns `a` and `a_hat` per crop plus that crop's hold-out `skill`/`ci` from metrics.json.
- 12 returns per-crop **and** per-season (the guide row says both); 14 returns spatial **and** LOYO.
- 2 adds `insights_detail`; insights built on an older model count as `pending` (never shown stale).
- Model v3 (Role A): the simulator also shifts `IMD_tmax`/`IMD_tmin` and scales `IMD_rain` in the daily
  files, and recomputes the IMD + monthly timing features with `imd_normals.parquet`
  (`backend/app/weather.py`). `imd_normals.parquet` is required when the model uses `imd_*` features.
- `feature_meta.json` is a **list** (as written by `pipeline/08_export.py`); the backend also accepts a dict.
