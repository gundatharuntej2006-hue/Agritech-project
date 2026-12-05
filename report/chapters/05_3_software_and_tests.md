## 5.3 Software and tests

<!-- Writer: Role B (Tharun) for this backend part; Role D (Kunal) writes 05_3_user_interface.md with
     screenshots. Test and audit counts are filled in by scripts/build_report.py when it runs them. -->

### 5.3.1 Architecture

The system has three layers connected only through files with a fixed format (the *artefact contract*):

```
Role A pipeline (pipeline/01-08, core/)  --->  artifacts/            model.joblib, metrics.json, panel_ui.parquet,
                                                                     test/loyo predictions, normals, imd_normals,
                                                                     feature_meta.json, filter_log.json, daily/
Role C insights (insights/01-05)         --->  artifacts/insights/   insights.json, scenarios, vulnerability,
                                                                     response curves, drought, districts.geojson
FastAPI backend (backend/)   reads both, serves 18 JSON endpoints under /api
React frontend (frontend/)   calls the API only; never computes or stores a result
scripts/audit.py             recomputes every reported number from the raw prediction files
```

Feature engineering lives in one shared package, `core/`, used both by the training pipeline and by
the API's what-if simulator. The simulator therefore cannot drift from the model: with a zero weather
change it reproduces the stored features and the model's prediction exactly, which a test and the audit
both check.

### 5.3.2 API

| Group | Endpoints | Purpose |
|---|---|---|
| Status | `GET /api/health`, `GET /api/model/status`, `POST /api/model/reload` | model state and insights readiness for the UI banner |
| Metadata | `/api/meta/options`, `/meta/districts`, `/meta/features` | selectors and the feature dictionary |
| History | `/api/history/yield`, `/history/weather` | yield, trend and anomaly by year; seasonal weather and normals |
| Prediction | `POST /api/simulate`, `GET /api/compare/crops` | what-if on a past season; anomaly and skill per crop |
| Research | `/api/research/summary`, `/ablation`, `/per-crop`, `/importance`, `/spatial` | Role A's results from metrics.json |
| Insights | `/api/insights/summary`, `/scenarios`, `/vulnerability`, `/curves` | Role C's results |

The full contract (inputs, response shapes, error codes) is in `docs/api_contract.md` and in the live
OpenAPI page at `/docs`. Apart from the model prediction in the simulator and crop comparison, the API
computes no numbers: it filters and returns the stored artefacts.

### 5.3.3 How the application avoids invented or stale numbers

- **Four model states.** At start-up the backend reports `trained`, `demo`, `training_required` (a
  contract file is missing) or `error` (a file failed to load). In the last two states every result
  endpoint returns HTTP 503, so the interface shows an explanation rather than numbers.
- **Demo data is always labelled.** Synthetic fixtures carry `"is_demo": true`; the API reports the
  `demo` state, the UI shows a banner, and the report builder and figure script refuse demo files.
- **Insights are tied to one model version.** Role C's results are served only if
  `insights.json.model_version` equals the loaded model's version; otherwise the insight endpoints return
  HTTP 404 "pending". Insights from an older model can therefore never appear next to a newer model.
- **Simulator honesty.** The simulator shifts every temperature column and scales every rainfall column of
  both weather sources, recomputes the features with the training code, and returns
  `confidence: "low"` with the list of features outside the training range.

### 5.3.4 Tests

Automated tests run with `pytest` (core, backend and insights) and Vitest (frontend):

- **Backend:** health; each of the four model states; HTTP 503 when no model is loaded; HTTP 404
  "pending" when insights are missing or built on another model version; 404 on an unknown selection;
  422 on invalid input; the simulator formula `y_hat = y_trend × exp(a_hat)`; simulator equality with
  the model on stored rows; the IMD columns move with a weather shift; and every research and insights
  endpoint returns exactly the content of its file.
- **Contract:** the JSON keys of every endpoint match the agreed shapes, so the frontend's types cannot
  break silently.
- **Audit tests:** deliberately corrupted copies of the artefacts (wrong skill, wrong LOYO value, a
  filter step that increases, a stale `model_version`, wrong drought skill, wrong vulnerability head)
  must each be caught by the audit.

On the final artefacts the test suite reports {{tests:passed}} passed tests. GitHub Actions runs all
tests, the audit on the demo fixtures and the frontend tests on every pull request.

### 5.3.5 Independent audit

Role B produced none of the results, so it owns the audit. `scripts/audit.py` recomputes the headline
numbers from the raw prediction files and compares them with `metrics.json` and `insights.json`:
baseline and model MAE, skill and its interval, anomaly R², yield-level gains, per-crop skill, the data
funnel, leave-one-year-out skill, drought and normal-year skill, the shortfall hit rate, the vulnerability
ranking and the scenario medians. It also checks structural guarantees: no duplicate panel keys, the
model file reproduces the stored predictions, and features recomputed from the daily weather files equal
the stored features. On the final artefacts the audit ran {{audit:total}} checks:
{{audit:passed}} passed and {{audit:failed}} failed.

### 5.3.6 Deployment

`docker compose up --build` starts the API (Python 3.13 image with exactly the library versions the model
was trained with) and the frontend (static build served by nginx). The artefact folder is mounted read-only,
so a new model release needs only new files and a reload, not a new image.
