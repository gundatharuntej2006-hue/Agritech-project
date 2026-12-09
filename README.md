# Agritech-project - Weather Impact Analysis for Agriculture

BAIP508 Environmental Science Project, Dept of AI & ML, BMSIT&M - batch 5A/A10 (guide: Prof. Niranjanamurthy M.).
Follows **Build Guide v2.1 (four roles)**.

| Role | Member | Owns | Branch |
|---|---|---|---|
| A - Data & ML | Atul Dhull | `config/ data/ core/ pipeline/ notebooks/ artifacts/` (except insights) | `atul` |
| B - Platform & Docs | Tharun Tej | `backend/ tests/backend/ scripts/ report/ slides/` (assembly), Docker, CI | `tharun` |
| C - Climate insights | Ritika Girish Kulkarni | `insights/ artifacts/insights/ tests/insights/` | `ritika` |
| D - Frontend & figures | Kunal | `frontend/ figures/ tests/frontend/ artifacts/insights/districts.geojson` | `kunal` |

> **Rule for the whole project:** no number goes into the report, slides or UI unless the pipeline
> produced it and it is stored in `artifacts/metrics.json` or `artifacts/insights/insights.json`.

## Setup (Windows PowerShell, from the repo root)

```powershell
py -3.13 -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Versions are pinned to Role A's training environment for model v3 (Python 3.13.2, scikit-learn
1.9.0, pandas 3.0.3, numpy 2.2.6) - `model.joblib` must be loaded with the same scikit-learn.
`core/` is an exact copy of Role A's `core/` from the `atul` branch (model v3); Role B never edits it.

## Role A - data pipeline and model (from the `atul` branch)

| Folder | Contents |
|---|---|
| `config/` | `config.yaml` (all thresholds), `district_aliases.csv` (hand-reviewed district renames) |
| `core/` | Shared code for all roles: seasons, weather features (NASA POWER + IMD), trend, model helpers |
| `pipeline/` | Steps 01-08: crops, district matching, weather downloads, features, panel, training, evaluation, export |
| `tests/core/` | Unit and leakage tests (`py -m pytest`) |
| `data/interim/district_map.parquet` | District -> point_id, lat, lon (for map and joins) |
| `artifacts/*.json` | metrics, filter log, feature metadata; `v1/`, `v2/` = earlier model versions for the report |

`artifacts/` (~210 MB: model, panel, daily weather) is not in git. Download the `artifacts-v1.2` zip from the
shared Drive folder and unzip it into the repository root; the git tag `artifacts-v1.2` marks the exact code
that produced it. Role C's `artifacts/insights/` files are tracked (tag `insights-v1.2.1`).
Build guides for all four roles: `docs/`.

Re-run the pipeline from raw data (IMD grids in `data/raw/imd_rain`, `data/raw/imd_temp`):

```powershell
py pipeline/01_load_crops.py; py pipeline/02_geo_match.py
py pipeline/03_fetch_power.py        # NASA POWER, ~45 min
py pipeline/03b_imd_district.py
py pipeline/04_season_features.py; py pipeline/04b_imd_features.py
py pipeline/05_build_panel.py; py pipeline/06_train.py
py pipeline/07_evaluate.py           # includes leave-one-year-out, ~40 min
py pipeline/08_export.py
```

Data sources: DES APY crop statistics (India Data Portal), NASA POWER daily API, IMD gridded rainfall
(0.25 deg) and temperature (1 deg), GADM 4.1.

## Demo fixtures (step B3) - so nobody is blocked

`artifacts_demo/` holds the full contract with **synthetic** values (2 states, 3 districts, 3 crops):
every Role A file (section 4.1, model v3: incl. `imd_normals.parquet`, `IMD_*` daily columns, IMD + timing features) and `artifacts_demo/insights/` with every Role C file plus a
3-district `districts.geojson` (section 4.2). `metrics.json` and `insights.json` carry `"is_demo": true`.
**Never copy a number from it into the report.** Regenerate with:

```powershell
py scripts/make_demo_artifacts.py          # ~1-2 min -> artifacts_demo/
```

- Role C: copy `artifacts_demo\*` into `artifacts\` (or point your scripts at it) to run `insights/01-05`.
- Role D: run the demo API (below) and build every page against it.

## Run the API (step B2)

```powershell
.\scripts\run_dev.ps1        # API on :8000 (artifacts/ if present, else artifacts_demo/), UI on :5173 if frontend/ exists
# or by hand:
$env:ARTIFACT_DIR="artifacts_demo"; py -m uvicorn backend.app.main:app --reload   # http://localhost:8000/docs
```

API contract (18 endpoints, model states, pending insights): [docs/api_contract.md](docs/api_contract.md).
After Role A or C delivers new files: `POST /api/model/reload` (or restart).

## Tests, audit, CI (steps B5-B6)

```powershell
py -m pytest                         # core + backend + insights tests
py scripts/audit.py                  # audits artifacts/ - must print only PASS before any report version
py scripts/audit.py artifacts_demo   # on the demo: exactly 2 FAILs ("not demo") - intended
.\scripts\run_all.ps1                # pytest + Role D's vitest + audit + report build
```

GitHub Actions (`.github/workflows/ci.yml`) runs pytest, the audit on the demo, and Role D's vitest on every pull request.

## Report, slides and viva (step B8)

Every role writes its chapters as Markdown in `report/chapters/` (who writes what: [report/README.md](report/README.md)).
Results are **placeholders** such as `{{metrics:test.skill:pct}}`; `scripts/build_report.py` fills them from the
audited artefacts, appends a number-trace table, and refuses demo data, a failing audit/tests or an unknown key.

```powershell
py scripts/build_report.py artifacts_demo --demo --skip-tests   # layout preview -> report/build/report_DEMO.md
py scripts/build_report.py --final                             # submission -> report/build/report.md
py scripts/build_report.py --slides                            # slides/deck.md -> slides/build/deck.md
py scripts/export_report.py                                    # -> report.docx, report.pdf (Word), deck.pptx
py scripts/make_evs_deck.py                                    # slides/evs_review.md -> slides/build/EVS_Review2.pptx
```

`make_evs_deck.py` fills the department's BAIP508 Review 2 format (`slides/evs-review2-template.pptx`, 12 slides)
from `slides/evs_review.md`. Its numbers go through `build_report.py` and its citations are renumbered into an IEEE
list. It needs `pip install python-pptx`. Fill in the USNs on the title slide (in `slides/evs_review.md`).

`export_report.py` only changes the layout. It needs pandoc (`pip install pypandoc_binary` is enough) and, for
the PDF, Microsoft Word. It leaves out the number-trace appendix, which stays in `report.md` for the row-by-row
check. The PowerPoint export uses `slides/evs-reference.pptx`, based on the BMSIT&M EVS Review 1 layout. The ablation chart, marked Slide 7A in the source, appears immediately after the hold-out results. The source keeps the existing slide identifiers for presenter references.

Viva notes for Role B: [report/viva_role_b.md](report/viva_role_b.md).

## Docker (step B7)

```powershell
$env:ARTIFACTS="./artifacts_demo"; docker compose up --build api   # API only, demo data
docker compose up --build                                          # API + UI on real artifacts/ (needs Role D's frontend/)
```

## Full run (guide E.1)

```powershell
py pipeline/01_load_crops.py ... py pipeline/08_export.py   # Role A -> tag artifacts-v1
py insights/01_scenarios.py ... py insights/05_summary.py   # Role C -> tag insights-v1
py figures/make_map_data.py; py figures/make_figures.py     # Role D
py -m pytest; py scripts/audit.py                           # Role B: only PASS lines
docker compose up --build
```

## Working rules (guide 2.1)

Each role works on its own branch; every pull request is reviewed by a member of another role.
Role B never edits pipeline or insights code to "fix" a number - it files an issue for the owner.
