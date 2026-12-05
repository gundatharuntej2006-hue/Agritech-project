# Report assembly (guide B8) - Role B assembles, every role writes its chapters

Each chapter is one Markdown file in `report/chapters/`. `scripts/build_report.py` joins them in order,
fills in every number from the audited artefacts and writes `report/build/report.md` with a number-trace
appendix. **Nobody types a result into a chapter**: write a placeholder instead.

| File in `report/chapters/` | Section | Writer | Source |
|---|---|---|---|
| `00_abstract.md` | Abstract | B drafts, all review | metrics.json, insights.json |
| `01_introduction.md` | 1 Introduction | B | literature |
| `02_literature_survey.md` | 2 Literature survey | B | cited papers |
| `03_problem_statement.md` | 3 Problem statement and objectives | B | guide 1.1 |
| `04_methodology.md` | 4 Methodology | **A (Atul)** | config.yaml, core/, Part A |
| `05_1_model_results.md` | 5.1 Model results | **A (Atul)** | metrics.json, filter_log.json |
| `05_2_climate_impact.md` | 5.2 Climate impact results | **C (Ritika)** | insights.json |
| `05_3_software_and_tests.md` | 5.3 Software and tests (backend) | B | audit output, test report |
| `05_3_user_interface.md` | 5.3 User interface, screenshots | **D (Kunal)** | running app on real artefacts |
| `06_outcomes.md` | 6 Outcomes and remaining work | **C leads**, all agree | results + discussion |
| `references.md` | References | B (add yours) | - |

Figures: Role D's `figures/make_figures.py` writes `figures/out/*.png`; reference them as
`![Figure 4: ...](../../figures/out/fig4_scenarios.png)`.

## Placeholders

```
{{metrics:test.skill:pct}}                               -> NN.N%
{{metrics:test.skill_ci_district:ci_pct}}                -> NN.N% to NN.N%
{{metrics:data.series_ge_min_years:int}}                 -> NNN,NNN
{{metrics:per_crop[crop=Rice].skill:pct}}                -> list entry selected by a key
{{insights:scenarios[name=T+2,P-20].median_impact_pct:pct_value_signed}}   -> -N.N%
{{insights:top_vulnerable.0.district}}                   -> list index
{{audit:passed}}  {{audit:failed}}  {{tests:passed}}     -> computed while building
```

Formats: `raw` (default), `int`, `f2`, `f3`, `f4`, `pct` (fraction -> %), `pct_signed`, `pct_value`
(already in %), `pct_value_signed`, `ci_pct`, `ci_f3`, `list`. An unknown key stops the build, so a renamed
metric can never leave a stale number behind.

## Build

```powershell
py scripts/build_report.py artifacts_demo --demo --skip-tests   # layout preview now (stamped DEMO)
py scripts/build_report.py                                     # real artefacts: refuses demo data,
                                                               # refuses if audit or tests fail
py scripts/build_report.py --final                             # also refuses if a chapter is missing
```

## Writing rules (guide B8 - everyone)

- Say "suggests" unless a confidence interval supports a claim; never "proves".
- A relative MAE reduction is not "variance explained"; use anomaly R² for that.
- Scenario impacts are model estimates from historical weather-yield relations, not forecasts - say so every time.
- State the limitations: centroid weather, reporting noise in district statistics, no irrigation data,
  single test window, districts dropped by boundary changes.
- Before submission: run the audit, build with `--final`, and check the number-trace appendix row by row
  against metrics.json and insights.json.

## Submission checklist (Role B)

- [ ] `py scripts/audit.py` prints only PASS on artifacts-v1 + insights-v1
- [ ] `py -m pytest` passes; CI green on main
- [ ] all chapter files delivered; `build_report.py --final` succeeds
- [ ] number-trace appendix checked row by row
- [ ] figures regenerated from the final artefacts (Role D) and referenced in Ch. 4-6
- [ ] every reference opened and checked
- [ ] report exported to the department format (Word/PDF) from `report/build/report.md`
- [ ] slides assembled (`slides/`), viva rehearsed with all four presenting
