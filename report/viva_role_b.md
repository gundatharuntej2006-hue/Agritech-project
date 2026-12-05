# Viva preparation - Role B (Tharun)

Short answers to rehearse aloud. Each points to the code that proves it - be ready to open the file.

## Questions the guide assigns to Role B

**How can the app never show stale or invented numbers?**
1. The API computes nothing except the model prediction; every other number is read from
   `metrics.json` (Role A) or `insights.json` (Role C) - `backend/app/routers/`.
2. Four model states. If a contract file is missing or fails to load, the state is `training_required`
   or `error` and every result endpoint returns 503, so the UI shows a message, not numbers -
   `backend/app/state.py`.
3. Demo data carries `"is_demo": true`; the API reports `demo` and the UI shows a banner; the report
   builder and the figure script refuse demo files.
4. Insights are served only if `insights.json.model_version` equals the loaded model's version;
   otherwise 404 "pending" - `backend/app/routers/insights.py`. A new model therefore hides old insights
   until Role C reruns them.
5. The report is generated: chapters contain placeholders, `scripts/build_report.py` fills them from the
   audited files and refuses to run if the audit or tests fail.

**What happens in the app when the model is missing?** (with D)
`/api/model/status` returns `training_required` with the missing file names; endpoints 3-14 return 503
and the UI banner shows "Model training is required before project results can be displayed." with
the missing files, instead of charts (`frontend/src/components/StatusBanner.tsx`, Role D). If only Role C's files are missing, the model
pages work and the climate pages show "Climate insights pending." (404 with status "pending").
Demonstrate: rename `artifacts/model.joblib`, `POST /api/model/reload`, show the banner; rename it back.

## Likely follow-ups

**How does the audit work, and why is it yours?** Role B produced none of the numbers, so it can check them
independently. `scripts/audit.py` recomputes the headline MAE, skill, R², yield gains, per-crop skill,
LOYO skill, drought skill, shortfall hit rate, vulnerability order and scenario medians from the raw
prediction files, and checks structure: funnel never increases, no duplicate keys, the model file
reproduces the stored predictions, recomputed features equal stored ones. Tests corrupt copies of the
files on purpose to prove the audit catches each kind of error (`tests/backend/test_audit.py`).

**How do you know the simulator uses the same features as training?** It calls the same `core/`
functions (`backend/app/weather.py`). With zero change it reproduces the stored features and the stored
prediction exactly - a test and an audit check. Since model v3 it also shifts the IMD temperature columns
and scales IMD rainfall, then recomputes the IMD and monthly features with the training normals.

**Can a +2 °C result be trusted?** The simulator flags `confidence: "low"` and lists every feature outside
the training range (min/max from `feature_meta.json`). Climate scenario results are model estimates
from historical relations, not forecasts (Ritika answers the details).

**Why must scikit-learn be pinned?** `model.joblib` is a pickled scikit-learn object; another version may
fail to load or behave differently. The API image uses exactly Role A's training versions
(`backend/requirements.txt`).

**Why FastAPI and Docker?** FastAPI validates inputs (422 on a temperature change outside ±3 °C) and
publishes the contract at `/docs` for Role D. Docker makes `docker compose up` start API and UI the same
way on any machine; the artefacts are mounted read-only, so a new model needs only new files.

**What is tested?** Health, all four model states, 503/404/422 behaviour, the simulator formula
`y_hat = y_trend × exp(a_hat)`, simulator equality, IMD shifts, every research/insights endpoint against
its file, every endpoint's JSON keys (contract), audit tamper tests, report builder refusals. CI runs
pytest, the audit on demo fixtures and Role D's Vitest on every pull request.

**What would you add with more time?** Automatic release check (audit + build in CI when artifacts-v1 is
tagged), API response caching, authentication if deployed publicly, an end-to-end browser test of the
simulator.
