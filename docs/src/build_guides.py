"""Builds the four build-guide PDFs (complete, Role A, Role B, Role C) from HTML via headless Edge.
Code listings are read from the repository, so the guides always match the code."""
import html
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs"
SRC = Path(__file__).resolve().parent
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


def code(path_or_text, title=None):
    p = ROOT / path_or_text if "\n" not in path_or_text and len(path_or_text) < 200 else None
    txt = p.read_text(encoding="utf-8") if p is not None and p.exists() else path_or_text
    head = f'<div class="ctitle">{html.escape(title)}</div>' if title else ""
    return f'{head}<pre>{html.escape(txt.rstrip())}</pre>'


def table(header, rows, cls=""):
    th = "".join(f"<th>{h}</th>" for h in header)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>'


def box(text, kind="note"):
    return f'<div class="box {kind}">{text}</div>'


def blanks(rows, cols=1):
    return [[r] + ["________"] * cols for r in rows]


def snippet(name):
    return (SRC / "snippets" / name).read_text(encoding="utf-8")


COVER = """
<div class="cover">
 <div class="dept">Department of Artificial Intelligence and Machine Learning<br>
 <span>BMS Institute of Technology &amp; Management, Bengaluru</span></div>
 <div class="course">ENVIRONMENTAL SCIENCE PROJECT - BAIP508</div>
 <h1 class="title">Machine Learning-Based<br>Weather Impact Analysis<br>for Agriculture</h1>
 <div class="sub">{sub}</div>
 <div class="roles">{roles}</div>
 {meta}
 {team}
 <div class="ver">Build Guide | version 2.1 (four roles) | December 2026</div>
</div>"""
META = table(["Section and Batch", "Guide", "Academic Year"], [["5A / A10", "Prof. Niranjanamurthy M.", "2026-27"]])
TEAM = table(["Sl No", "USN", "Name", "Role"],
             [["1", "1BY24AI048", "Tharun Tej", "Role B - Platform &amp; Documentation Engineer"],
              ["2", "1TD24AI036", "Atul Dhull", "Role A - Data &amp; ML Engineer"],
              ["3", "1TD24AI094", "Kunal", "Role D - Frontend &amp; Visualisation Engineer"],
              ["4", "1TD24AI150", "Ritika Girish Kulkarni", "Role C - Climate Impact &amp; Insights Analyst"]])
ROLE_LINE = ("Role A: Data &amp; ML Engineer | Role B: Platform &amp; Documentation Engineer | "
             "Role C: Climate Impact &amp; Insights Analyst | Role D: Frontend &amp; Visualisation Engineer")

CHANGES = f"""
<h1 class="part" id="s0">What changed in version 2.x</h1>
{table(["Change", "Why"], [
 ["Four roles instead of two: Role A (Atul), Role B (Tharun), new Role C (Ritika), new Role D (Kunal).", "One person per role. Role C takes the climate-impact analysis; Role D takes the frontend, the map and every figure. Nobody blocks anybody."],
 ["Crop data source fixed: official DES APY file from the India Data Portal (1997-98 to 2022-23, with unit columns).", "The common data.gov.in CSV stops at 2015, which leaves no 2016-2020 hold-out."],
 ["Step A1 drops the <code>Total</code> season, keeps only 1997-2020 and filters on the production-unit column.", "<code>Total</code> rows double-count every crop."],
 ["Step A2: state aliases applied once in A1; GADM multi-part districts dissolved; Telangana fallback implemented; alias rows with an empty target drop known wrong fuzzy matches.", "Bugs in the v1 code: Odisha rows were silently lost and duplicate GADM keys broke the m:1 join."],
 ["Shared modelling code moved to <code>core/model.py</code>; normals helpers <code>compute_normals</code> and <code>departures_df</code> added to <code>core/features.py</code>.", "One copy of every formula for training, LOYO, tests and Role C."],
 ["New hand-off files: <code>loyo_predictions.parquet</code> (A to C) and <code>artifacts/insights/</code> (C to B).", "Role C needs row-level LOYO predictions; Role B shows Role C's results."],
 ["Report chapters split by owner; each person writes and presents their own part.", "Balanced load (about 30 / 26 / 22 / 22 %)."]])}
"""

OVERVIEW = f"""
<h1 class="part" id="s1">1. Project Overview</h1>
<h2>1.1 What we are building</h2>
<p>A system that measures how much seasonal weather changes crop yields in Indian districts, after removing each
district's long-term technology trend. It combines government crop statistics (1997-2020) with NASA daily weather,
trains a two-stage machine learning model, evaluates it honestly against a no-weather baseline, uses the model to
estimate how vulnerable each district is to warming and drought, and presents everything in a web application and a
project report.</p>
{box("<b>Problem statement.</b> Given the weather a cropping season actually experienced, how much better can a district's crop yield be estimated than by extrapolating that district's own historical yield trend - and which crops and districts are most exposed to a warmer, drier climate?", "green")}
<h2>1.2 Final deliverables</h2>
<ul>
<li><b>Data pipeline</b> that turns raw downloads into a clean district-crop-season-year panel (Role A).</li>
<li><b>Trained model and evaluation</b>: trend model, weather-anomaly model, skill score with confidence interval, ablation, spatial and leave-one-year-out experiments (Role A).</li>
<li><b>Climate impact insights</b>: warming and rainfall scenarios for every district, district vulnerability ranking, crop response curves, drought-year analysis and map data (Role C).</li>
<li><b>Web application</b>: FastAPI backend (Role B) and React frontend with six pages plus a Climate Risk map, including a what-if weather simulator (Role D).</li>
<li><b>Figures</b>: every chart and map in the report and slides, generated from the artefacts by script (Role D).</li>
<li><b>Verification</b>: unit tests, API tests and an audit script that recomputes every reported number, including Role C's (Role B).</li>
<li><b>Report, slides and viva</b> in the department format; each role writes and presents its own chapters (Role B assembles).</li>
</ul>
{box("<b>Rule for the whole project:</b> no number goes into the report, slides or UI unless it was produced by the pipeline and stored in <code>artifacts/metrics.json</code> or <code>artifacts/insights/insights.json</code>. Earlier draft numbers (R&sup2; 0.92, +0.51% skill, 135,375 rows, etc.) must not be reused unless your own run reproduces them. Results tables in this guide are deliberately blank.", "warn")}
<h2>1.3 Data needed</h2>
{table(["Dataset", "Where to get it", "Save as", "Used for"], [
 ["District-wise crop area, production and yield (APY), DES, Ministry of Agriculture, 1997-98 to 2022-23", "India Data Portal: dataset <i>area-production-yield-apy</i>, resource \"Crop Wise Area Production Yield\" (CSV, about 56 MB, ODC-By licence)", "data/raw/crop_production.csv (renamed, contents unchanged)", "Yield target"],
 ["NASA POWER daily agroclimatology", "power.larc.nasa.gov API (no key needed), downloaded by script", "data/raw/power/&lt;point_id&gt;.json", "Weather features"],
 ["GADM level-2 boundaries for India, version 4.1", "geodata.ucdavis.edu/gadm/gadm4.1/shp/gadm41_IND_shp.zip", "data/raw/gadm41_IND_2.shp (+ .dbf .shx .prj .cpg)", "District centroids, map"]])}
<p class="small">The APY file has columns <code>year</code> ("1997-1998"), <code>state_name</code>, <code>district_name</code>,
<code>crop_name</code>, <code>season</code> (Kharif, Rabi, Whole Year, Summer, Winter, Autumn and <b>Total</b>), <code>area</code>,
<code>area_unit</code>, <code>production</code>, <code>production_unit</code>. District names are the <i>current</i> names
(e.g. Belagavi, Prayagraj), which is why the alias table is needed. Do not edit the CSV; map columns in config.yaml.</p>
<h2>1.4 How the system fits together</h2>
<div class="flow">
 <div class="col a"><div class="ch">ROLE A - Data &amp; ML (Atul)</div>
  <div>A1 Crop data</div><div>A2 District geography</div><div>A3 Weather download</div><div>A4 Season features</div>
  <div>A5 Panel build</div><div>A6-A8 Exp. 1, trend, model selection</div><div>A9 Evaluation + experiments</div><div>A10 Export</div></div>
 <div class="col s"><div class="ch">SHARED CONTRACT</div>
  <div class="mono">artifacts/<br>model.joblib<br>metrics.json<br>panel_ui.parquet<br>test_predictions.parquet<br>loyo_predictions.parquet<br>normals.parquet<br>feature_meta.json<br>filter_log.json<br>daily/&lt;point_id&gt;.parquet<br><br>artifacts/insights/<br>insights.json<br>scenarios.parquet<br>vulnerability.csv<br>response_curves.json<br>drought.json<br>districts.geojson<br><br>core/ seasons features<br>power trend model</div></div>
 <div class="col c"><div class="ch">ROLE C - Climate Insights (Ritika)</div>
  <div>C1 Climate scenarios</div><div>C2 Vulnerability ranking</div><div>C3 Crop response curves</div><div>C4 Drought-year analysis</div><div>C5 Insights summary</div><div>C6 Results &amp; discussion</div></div>
 <div class="col b"><div class="ch">ROLE B - Platform (Tharun)</div>
  <div>B1 API design</div><div>B2 FastAPI backend</div><div>B3 Demo fixtures</div><div>B5 API tests</div><div>B6 Audit</div><div>B7 Docker</div><div>B8 Report assembly</div></div>
 <div class="col d"><div class="ch">ROLE D - Frontend (Kunal)</div>
  <div>D1 React app shell</div><div>D2 Six pages</div><div>D3 Simulator UI</div><div>D4 Climate Risk map</div><div>D5 Report figures</div><div>D6 UI tests + demo</div></div>
</div>
<p class="caption">Figure 1. Role A writes <code>artifacts/</code>. Role C only reads them and writes <code>artifacts/insights/</code>. Role B serves both through the API and audits both. Role D only reads through the API and the files.<br>
<b>Final yield estimate: y_hat = y_trend &times; exp(a_hat); baseline: a_hat = 0 (season lands on its own trend).</b></p>
"""

ROLES = f"""
<h1 class="part" id="s2">2. The Four Roles</h1>
<p>The project has four roles with clean, one-directional hand-offs. <b>Role A</b> produces data, models and the headline
numbers. <b>Role C</b> uses the trained model to answer the climate-impact question. <b>Role B</b> builds the backend, checks every number independently and assembles the report. <b>Role D</b> builds
the user interface, the map and every figure. Nobody edits another role's folders.</p>
{table(["", "Role A - Data &amp; ML Engineer", "Role B - Platform &amp; Documentation Engineer", "Role C - Climate Impact &amp; Insights Analyst", "Role D - Frontend &amp; Visualisation Engineer"], [
 ["Member", "Atul Dhull", "Tharun Tej", "Ritika Girish Kulkarni", "Kunal"],
 ["Mission", "Leak-free dataset, trained models and statistically sound headline results.", "A reliable API, an independent audit of every number, and the assembled report.", "Turn the trained model into environmental findings: which crops and districts are most exposed to warming and drought.", "Make the results visible: the web interface, the vulnerability map and every figure in the report and slides."],
 ["Steps", "A1-A10", "B1-B3, B5-B8", "C1-C6", "D1-D6"],
 ["Owns folders", "config/ data/ core/ pipeline/ notebooks/ artifacts/ (except insights/)", "backend/ tests/backend scripts/ report/ and slides/ (assembly)", "insights/ artifacts/insights/ tests/insights/ notebooks/insights/", "frontend/ figures/ tests/frontend artifacts/insights/districts.geojson"],
 ["Reads", "Raw downloads", "artifacts/ and artifacts/insights/", "artifacts/ (model, panel_ui, daily, normals, loyo, metrics), core/", "API (B), metrics.json, insights files, GADM + district_map"],
 ["Writes in the report", "Ch. 4 Methodology; Ch. 5.1 Model results", "Abstract draft, Ch. 1-3, Ch. 5.3 Software and tests (backend), references, assembly", "Ch. 5.2 Climate impact results; Ch. 6 Outcomes and discussion (lead)", "All figures; Ch. 5.3 user interface section; slide design"],
 ["Presents", "Data, method, headline results", "Problem, testing, audit", "Climate scenarios, vulnerability, conclusions", "Live app demo and map"],
 ["Skills", "pandas, geopandas, REST download, feature engineering, scikit-learn, statistics", "FastAPI, pytest, Docker, technical writing", "scikit-learn inspection, scenario analysis, statistics, scientific writing", "React + TypeScript, Recharts, SVG maps, matplotlib, geopandas, Vitest"],
 ["Share of work", "about 30 %", "about 26 %", "about 22 %", "about 22 %"]])}
<h2>2.1 Working rules</h2>
<ul>
<li>Each role works on its own git branches; every pull request is reviewed by one member of another role.</li>
<li>Role B never edits pipeline or insights code to "fix" a number; it files an issue for the owner. Nobody edits the report's numbers by hand.</li>
<li>Role C never retrains or changes the model; if a model change is needed she files an issue for Role A.</li>
<li>Role D never computes a number in the UI or a figure script; it only displays values read from the API or the artefact files.</li>
<li>Weekly 30-minute sync: A shows new artefacts, C shows new insights, B shows the API and the audit output, D shows the app and figures.</li>
<li>The contract (Section 4) is frozen at the end of week 1. Changes need agreement from all four roles and a version bump.</li>
</ul>
<h2>2.2 Why nobody is blocked</h2>
{table(["Role", "Can start immediately with", "Switches to real inputs when"], [
 ["A", "Raw downloads (all public, no keys)", "-"],
 ["B", "Demo fixtures with the exact contract shapes (B3), including demo insights files", "M2 / M3 artefacts are tagged"],
 ["C", "Literature on drought years and crop heat thresholds, and Role B's demo artefacts to develop the scripts", "M3 artefacts are tagged (model.joblib, loyo_predictions.parquet)"],
 ["D", "Vite + React shell, page layouts and charts on Role B's demo API; district boundaries from GADM + district_map.parquet (already exist)", "B's API runs on real artefacts (M3) and insights are tagged (M4)"]])}
"""

SETUP = f"""
<h1 class="part" id="s3">3. Shared Setup</h1>
<h2>3.1 Repository layout</h2>
<p>Repository: <code>github.com/gundatharuntej2006-hue/Agritech-project</code>.</p>
{code('''Agritech-project/
|-- config/        config.yaml, district_aliases.csv                     (A)
|-- data/          raw/ interim/ processed/   (git-ignored)              (A)
|-- core/          seasons.py features.py power.py trend.py model.py      (A, used by B and C)
|-- pipeline/      01_load_crops.py ... 08_export.py                       (A)
|-- insights/      01_scenarios.py ... 06_summary.py                       (C)
|-- notebooks/     exploration only, never the source of numbers           (A, C)
|-- artifacts/     model.joblib metrics.json panel_ui.parquet ...          (A writes, B and C read)
|   `-- insights/  insights.json scenarios.parquet vulnerability.csv ...   (C writes, B reads)
|-- backend/app/   main.py simulate.py state.py routers/                   (B)
|-- frontend/src/  pages/ components/ api.ts                               (D)
|-- figures/       make_figures.py, out/*.png                              (D)
|-- tests/         core/ (A)  backend/ (B)  insights/ (C)  frontend/ (D)
|-- scripts/       audit.py make_demo_artifacts.py run_all.ps1             (B)
|-- report/ slides/                                                        (B assembles, D designs, all write)
|-- docs/          build guides (this document)
`-- docker-compose.yml README.md requirements.txt pytest.ini              (B)''')}
<h2>3.2 Environment</h2>
{code('''# one-time setup (Windows PowerShell; on Windows the Python launcher is "py")
git clone https://github.com/gundatharuntej2006-hue/Agritech-project.git; cd Agritech-project
py -m venv .venv; .\\.venv\\Scripts\\Activate.ps1
pip install pandas numpy scipy scikit-learn pyarrow pyyaml requests joblib `
            geopandas pyproj shapely rapidfuzz fastapi uvicorn httpx pytest
npm create vite@latest frontend -- --template react-ts
cd frontend; npm install; npm install recharts react-router-dom
npm install -D vitest @testing-library/react @testing-library/jest-dom jsdom''')}
<p class="small">Python 3.11-3.13 and Node 20 are fine (the pipeline was run on Python 3.13). Commit requirements.txt and package-lock.json.
<code>data/</code> and <code>.venv/</code> are in .gitignore; raw data is re-downloaded by scripts. <code>pytest.ini</code> sets
<code>pythonpath = .</code> so tests can import <code>core</code>.</p>
<h2>3.3 Configuration file</h2>
<p>Every threshold lives in one file so the report, code and audit always agree.</p>
{code("config/config.yaml", "config/config.yaml")}
"""

CONTRACT = f"""
<h1 class="part" id="s4">4. The Contract Between Roles</h1>
<h2>4.1 Artefacts written by Role A</h2>
{table(["File in artifacts/", "Written by", "Read by", "Contents"], [
 ["model.joblib", "A10", "API, C", "dict: model, features (ordered list), medians, encoder, version"],
 ["metrics.json", "A10", "API, UI, audit, report", "All headline results; schema in 4.3"],
 ["panel_ui.parquet", "A10", "API, C", "One row per state-district-crop-season-year: yield, y_trend, a, identity codes, features, point_id, lat, area_ha"],
 ["test_predictions.parquet", "A10", "audit, C", "Hold-out rows with a, a_hat, y_trend, yield_t_ha, y_hat"],
 ["loyo_predictions.parquet", "A10", "audit, C", "Leave-one-year-out rows (2002-2020): state, district, crop, season, crop_year, point_id, a, a_hat, err_model, err_base"],
 ["normals.parquet", "A4", "API simulator, C", "Training-era means per point_id and season (mu_*)"],
 ["feature_meta.json", "A10", "API, UI, C", "Feature name, unit, group, description, min/max (training years)"],
 ["filter_log.json", "A1, A5", "audit, report", "Row count after every filter step"],
 ["daily/&lt;point_id&gt;.parquet", "A10", "API simulator, C", "Daily POWER weather per point (for what-if and scenario recomputation)"]])}
<h2>4.2 Artefacts written by Role C (and the map file by Role D) in artifacts/insights/</h2>
{table(["File", "Written by", "Read by", "Contents"], [
 ["insights.json", "C5", "API, UI, figures, audit, report", "Version, created, is_demo, model_version, scenario list, top vulnerable districts, drought summary; schema in 4.4"],
 ["scenarios.parquet", "C1", "API, audit", "One row per state-district-crop-season-scenario: impact_pct (mean over 2011-2020), years, out_of_range_share, area_ha, reliable"],
 ["vulnerability.csv", "C2", "API, UI, report", "District ranking: area-weighted impact under the combined scenario, number of crops, main crop, out-of-range share"],
 ["response_curves.json", "C3", "API, UI", "Per crop and feature: grid x and yield effect in %"],
 ["drought.json", "C4", "API, audit, report", "Skill in drought vs normal years with CIs; shortfall detection rate; per crop and per year"],
 ["districts.geojson", "D4 (Role D)", "UI map, report figure", "Simplified district boundaries with point_id, vulnerability and hold-out skill"]])}
<h2>4.3 metrics.json schema (Role A)</h2>
<p>Keys are fixed in week 1. Values are placeholders (null) until the pipeline fills them.</p>
{code('''{
  "version": "1.0.0", "created": "<ISO time>", "is_demo": false,
  "years": {"start": 1997, "end": 2020, "train_end": 2015},
  "data": {"raw": null, "in_scope": null, "tonne_crops": null, "area_prod_present": null,
           "area_ge_min": null, "tails_trimmed": null, "matched_weather": null,
           "joined_weather": null, "series_ge_min_years": null,
           "series": null, "districts": null, "crops": null, "states": null},
  "experiment1": {"rows": null, "series_mean": {"r2": null, "mae": null},
                  "identity_only": {...}, "identity_weather": {...}},
  "selection": {"model": null, "feature_set": null, "cv_mae": {"<model>|<set>": null}},
  "test": {"rows": null, "mae_base": null, "mae_model": null, "skill": null,
           "skill_ci_district": [null, null], "r2_anomaly": null, "yield_gain": null,
           "yield_mae_trend": null, "yield_mae_model": null},
  "ablation":   [{"set": "identity_only", "mae": null, "skill": null, "ci": [null, null]}, ...],
  "per_crop":   [{"crop": "...", "n": null, "skill": null, "ci": [null, null]}],
  "per_season": [{"season": "...", "n": null, "skill": null, "ci": [null, null]}],
  "importance": {"heat": null, "water": null, "thermal_time": null, "cold": null,
                 "soil": null, "atmosphere": null},
  "spatial": {"district": {...}, "district_subsampled": {...}, "state": {...}},
  "loyo": {"skill": null, "ci": [null, null], "per_year": [{"year": null, "n": null, "skill": null}]},
  "rabi_check": {...}, "protocol": {...}
}''')}
<h2>4.4 insights.json schema (Role C)</h2>
{code('''{
  "version": "1.0.0", "created": "<ISO time>", "is_demo": false,
  "model_version": "<model.joblib version used>", "baseline_years": [2011, 2020],
  "scenarios": [{"name": "T+1", "temp_delta_c": 1, "rain_delta_pct": 0,
                 "median_impact_pct": null, "share_out_of_range": null}, ...],
  "top_vulnerable": [{"state": "...", "district": "...", "impact_pct": null, "main_crop": "..."}],
  "drought": {"years": [2002, 2009, 2014, 2015], "skill_drought": null, "ci_drought": [null, null],
              "skill_normal": null, "ci_normal": [null, null], "shortfall_hit_rate": null},
  "curves": {"crops": [...], "features": [...]}
}''')}
<h2>4.5 Shared core package (Role A writes, everyone imports)</h2>
{table(["Function", "Purpose", "Used by"], [
 ["core.seasons.window(season, Y)", "Start and end date of a season's weather window for crop year Y", "A, B simulator, C"],
 ["core.power.load_daily(point_id, base)", "Daily POWER data frame with -999 replaced by NaN", "A"],
 ["core.features.season_features(daily_slice, lat)", "All seasonal features for one window (dict)", "A, B, C"],
 ["core.features.add_departures(f, normals, point_id, season)", "Adds p_anom, t_anom, gdd_anom, wb_anom, gwet_anom to one feature dict", "B simulator"],
 ["core.features.compute_normals(feats, keep), departures_df(df, mu)", "Table versions: normals from chosen years; recompute departures", "A, C"],
 ["core.trend.rolling_trend(series_df)", "Stage A trend for each year using only earlier years", "A"],
 ["core.model.*", "Feature lists, learners, add_trend, fit, predict, skill, boot_skill, cv_table, grouped_importance", "A, C, audit"]])}
"""

GANTT_ROWS = [
    ("Contract, repo, environment, data downloads", "A+B+C+D", {1}),
    ("A1-A3 crop cleaning, district matching, weather download", "A", {1, 2}),
    ("A4-A6 season features, panel, Experiment 1", "A", {2, 3}),
    ("A7-A8 trend, model selection", "A", {3, 4}),
    ("A9-A10 evaluation, CIs, ablation, spatial, LOYO, export", "A", {4, 5}),
    ("B1-B3 API design, backend, demo fixtures", "B", {1, 2, 3}),
    ("D1-D3 frontend shell, pages, simulator on demo API", "D", {2, 3, 4, 5}),
    ("B5-B6 tests and audit script", "B", {4, 5, 6}),
    ("D4 map boundaries; figure script on demo data", "D", {2, 3, 4}),
    ("Drought-year and heat-threshold literature", "C", {1, 2, 3}),
    ("C1-C4 scripts written and tested on demo artefacts", "C", {3, 4, 5}),
    ("C1-C5 run on real artefacts; insights export", "C", {6, 7}),
    ("D4-D6 map values, final figures, UI tests on real data", "D", {6, 7}),
    ("Integration on real artefacts, Docker", "A+B+C+D", {6, 7}),
    ("Report chapters (each owner); D figures; B assembles", "A+B+C+D", {5, 6, 7, 8}),
    ("Final audit, rehearsal, submission", "A+B+C+D", {8})]
GANTT = ('<table class="gantt"><thead><tr><th>Task</th><th>Role</th>'
         + "".join(f"<th>W{w}</th>" for w in range(1, 9)) + "</tr></thead><tbody>"
         + "".join(f"<tr><td>{t}</td><td>{r}</td>" + "".join(
             f'<td class="g{r.replace("+", "")}">{r}</td>' if w in ws else "<td></td>" for w in range(1, 9)) + "</tr>"
             for t, r, ws in GANTT_ROWS) + "</tbody></table>")

TIMELINE = f"""
<h1 class="part" id="s5">5. Timeline and Milestones</h1>
{GANTT}
<p class="caption">Figure 2. Eight-week plan. Blue = Role A, orange = Role B, teal = Role C, red = Role D, violet = everyone.</p>
{table(["Milestone", "End of", "Done when"], [
 ["M1 Contract frozen", "Week 1", "Artefact list, metrics.json and insights.json keys, API endpoints agreed and committed"],
 ["M2 Panel v0", "Week 3", "panel.parquet and filter_log.json delivered; B replaces the demo panel"],
 ["M3 Artefacts v1", "Week 5", "model.joblib, metrics.json, test_predictions, loyo_predictions, daily/ delivered and tagged artifacts-v1"],
 ["M4 Insights v1", "Week 7", "artifacts/insights/ complete and tagged insights-v1"],
 ["M5 Audit green", "Week 7", "scripts/audit.py passes on artifacts-v1 + insights-v1; app (all pages + map) runs with docker compose up"],
 ["M6 Submission", "Week 8", "Report and slides use only audited numbers and scripted figures; viva rehearsed with all four presenting"]])}
"""

PART_A = f"""
<h1 class="part" id="pa">Part A - Role A: Data &amp; ML Engineer (Atul Dhull)</h1>
<h2>A.0 Mission and definition of done</h2>
<p>Turn three public datasets into a clean panel, engineer agronomic weather features, train the two-stage model and
measure - with uncertainty - how much weather improves on the trend-only estimate.</p>
<ul>
<li>Pipeline runs end to end from raw files with <code>py pipeline/01_...py</code> to <code>08_...py</code>, no manual edits.</li>
<li>Every filter step logs its row count; every join is asserted many-to-one.</li>
<li>No information from 2016-2020 is used to build training targets, normals or model choices (tested).</li>
<li>metrics.json is complete, and every headline number has a 95% confidence interval.</li>
<li>Core unit tests pass (Section A.11); loyo_predictions.parquet and daily/ are delivered to Role C.</li>
</ul>
{box("<b>Status (6 December 2026): Role A pipeline complete.</b> Model v3.0.0 (Random Forest, crop/place codes + NASA POWER + IMD gridded rain and temperature + monthly timing features, predictions shrunk x0.5, trend = 0.3 Theil-Sen + 0.7 mean of last 3 years). Code: branch <code>atul</code>, tag <code>artifacts-v1</code>; artefacts zip on the shared Drive. Hold-out 2016-2020: skill +0.56% [0.33, 0.77]; leave-one-year-out +1.68% [1.17, 2.23]; 16 of 36 crops with CI above zero (incl. rice, maize, groundnut). v1 and v2 results are kept for the report. All listings in Part A are the actual repository files.", "green")}

<h2>A.1 Step A1 - Crop data</h2>
<ol>
<li>Download the APY CSV (Section 1.3) and save it as <code>data/raw/crop_production.csv</code>; do not edit it.</li>
<li>Check the columns, <code>season</code> values, year format and unit columns (done: all area in hectares, all production in tonnes).</li>
<li><code>crop_columns</code>, <code>valid_seasons</code> and <code>tonne_unit</code> in config.yaml are already filled for this file.</li>
<li>Run the script and check that the counts in <code>filter_log_crops.json</code> only go down.</li>
</ol>
{code("pipeline/01_load_crops.py", "pipeline/01_load_crops.py")}
<p class="small">Why these filters: the <code>Total</code> season would double-count every crop; units other than tonnes make yield meaningless
(the crop list is kept as a second guard); areas under 200 ha are dominated by rounding; extreme 0.5% tails per crop are usually
data-entry errors. State renames (Orissa &rarr; Odisha, Ladakh &rarr; Jammu And Kashmir as in GADM 4.1) are applied once, here.</p>

<h2>A.2 Step A2 - District geography</h2>
<ol>
<li>Download GADM 4.1 India and unzip the level-2 files to <code>data/raw/</code>.</li>
<li>Dissolve districts that GADM stores as several rows, then compute centroids in an equal-area projection (Asia South Albers).</li>
<li>Match names in three passes: exact, hand-made alias table, Jaro-Winkler &ge; 0.84 within the same state; then a Telangana fallback for pre-2014 Andhra Pradesh districts.</li>
<li>Open <code>district_match_report.csv</code> and check every fuzzy match by eye; add renamed districts to the alias table, and add wrong matches with an <b>empty</b> target so they are dropped.</li>
<li>Drop unmatched and newly created districts rather than guessing coordinates; the script prints how many records were lost.</li>
</ol>
{code("pipeline/02_geo_match.py", "pipeline/02_geo_match.py")}
{code("config/district_aliases.csv", "config/district_aliases.csv (reviewed by hand)")}
<p class="small">Known traps: GADM 4.1 has only Telangana's 10 older districts, so the newer Telangana districts are dropped;
renamed districts (Bengaluru Urban &rarr; Bangalore, Prayagraj &rarr; Allahabad) need alias rows; wrong fuzzy matches (Prayagraj &rarr;
Pratapgarh, Balasore &rarr; Balangir, Korea &rarr; Korba) are overridden; districts created after 1997 have short series and would also
be removed by the 10-year rule. Report the coverage honestly.</p>

<h2>A.3 Step A3 - Weather download (NASA POWER)</h2>
<p>One request per district point returns all eight variables for 1997-2021 (about 4 s each, about 45 minutes for 654 points).
The script caches each response and retries network errors, so it can be stopped and restarted. Check a few files by hand
(values in &deg;C, mm/day, %, m/s, MJ/m&sup2;/day, soil wetness 0-1).</p>
{code("pipeline/03_fetch_power.py", "pipeline/03_fetch_power.py")}
{code("core/power.py", "core/power.py")}

<h2>A.4 Step A4 - Season windows and features</h2>
<h3>A4.1 Season windows</h3>
{code("core/seasons.py", "core/seasons.py")}
<h3>A4.2 Feature functions (shared core package)</h3>
{code("core/features.py", "core/features.py")}
{table(["Group", "Features", "Meaning"], [
 ["Thermal (5)", "t_mean, t_max, t_min, t_p95_max, dtr", "Average heat, hottest days, day-night range"],
 ["Water (5)", "p_tot, n_rain, n_heavy, d_max, cv_p", "Total rain, rainy days, extreme rain, longest dry spell, unevenness"],
 ["Thermal time &amp; stress (3)", "gdd, n_heat, n_cold", "Growing degree days (10-30 &deg;C), days above 35 &deg;C, nights below 10 &deg;C"],
 ["Departures (3)", "p_anom, t_anom, gdd_anom", "Difference from the 1997-2015 normal of that place and season"],
 ["Atmosphere (3)", "rh, ws, srad", "Humidity, wind, solar radiation (total = 19 core features)"],
 ["Extensions (6)", "edd30, et0, wb, wb_anom, gwet, gwet_anom", "Heat above 30 &deg;C, crop water demand, rain minus demand, root-zone soil wetness"]])}
<h3>A4.3 Build the season feature table</h3>
{code("pipeline/04_season_features.py", "pipeline/04_season_features.py")}
{box("<b>Verify the Rabi year before modelling.</b> Step 06 prints <code>rabi_check</code>: correlations of wheat yield anomalies with temperature and rainfall departures of Nov(Y)-Mar(Y+1) and of Nov(Y-1)-Mar(Y). The physically sensible alignment is the one where a warmer season goes with lower wheat yield (negative correlation). Keep the alignment supported by the APY documentation (crop year 2015-16 = Rabi sown Nov 2015) and by this evidence, and give both numbers to Role C for the report. A one-year error here silently removes the Rabi signal.", "green")}

<h2>A.5 Step A5 - Build the panel</h2>
{code("pipeline/05_build_panel.py", "pipeline/05_build_panel.py")}

<h2>A.6 Step A6 - Experiment 1: why direct yield regression misleads</h2>
<p>Before the two-stage model, show the trap the project avoids. On the same train (&le; 2015) / test (2016-2020) split, fit three
predictors of raw yield (t/ha): (1) the series mean from training years (no ML, no weather); (2) HistGradientBoosting on identity
codes only (crop, season, state); (3) the same model on identity + 19 weather features. Report R&sup2; and MAE for each on the same rows.
If (1) is as good as (3), high R&sup2; comes from crop and district differences, not weather - which motivates detrending. This is the
first block of step 06 (listing in A.8).</p>

<h2>A.7 Step A7 - Stage A: trend</h2>
<p>Each year's trend value is predicted only from earlier years of the same series (rolling origin), using the robust Theil-Sen
slope, clipped to 0.3-3&times; the historical mean. Training and test anomalies are produced the same way, so the model learns the
target it is tested on. The first 5 years of every series have no trend and are dropped from Stage B.</p>
{code("core/trend.py", "core/trend.py")}

<h2>A.8 Step A8 - Stage B: weather-anomaly model</h2>
<p>Target: log-ratio anomaly a = ln(yield / trend). Compare three learners (Ridge, Random Forest, HistGradientBoosting with L1
loss) and three feature sets with 3-fold expanding-window CV inside 1997-2015; choose the best by CV MAE. Medians for missing
values and the 1/99% winsor limits are computed inside each fold. The 2016-2020 data are not touched.</p>
{code("core/model.py", "core/model.py (shared modelling helpers)")}
{code("pipeline/06_train.py", "pipeline/06_train.py (Experiment 1, trend, Rabi check, CV selection)")}
<p class="small">Normals are computed on 1997-2015; inside CV folds this gives the early folds a small look-ahead. This is recorded
in <code>metrics["protocol"]</code>; for a strict result, recompute normals per fold.</p>

<h2>A.9 Step A9 - Evaluation and experiments</h2>
<p>The hold-out (2016-2020) is opened once. Step 07 computes, in order: the headline skill with a district-cluster bootstrap CI,
anomaly R&sup2;, yield MAE gain, per-crop and per-season skill (groups with &ge; 200 test rows), ablation (identity only / weather only /
identity + weather), grouped permutation importance, the spatial comparison (state panel vs district panel subsampled to the same
size, 10 repeats) and leave-one-year-out (2002-2020, trend and normals refitted without year t, year-bootstrap CI). The LOYO
row-level predictions are handed to Role C for the drought analysis.</p>
{code("pipeline/07_evaluate.py", "pipeline/07_evaluate.py")}

<h2>A.10 Step A10 - Export artefacts</h2>
{code("pipeline/08_export.py", "pipeline/08_export.py")}
<p>Hand over by tagging a git release (<code>artifacts-v1</code>) and telling Role B and Role C. If the model changes later, bump the
version so Role C reruns the insights (the audit checks this).</p>

<h2>A.11 Core unit tests (tests/core)</h2>
{table(["Test", "Expectation", "Status"], [
 ["Rabi window", "window('Rabi', 2020) == (2020-11-01, 2021-03-31)", "pass"],
 ["Kharif / Winter windows", "Jun 1 - Oct 31 of Y; Oct 1 Y - Jan 31 Y+1", "pass"],
 ["Extreme degree days", "Tmax 40, Tmin 32 &rarr; 6.0; Tmax 28 &rarr; 0; Tmax 35, Tmin 25 &rarr; 5/&pi;", "pass"],
 ["FAO-56 check", "et0_fao56 on FAO-56 Example 18 inputs &asymp; 3.9 mm/day", "pass"],
 ["Dry spell", "12 consecutive zero-rain days inside a wet window &rarr; d_max == 12", "pass"],
 ["Leakage (3 tests)", "Changing every 2016-2020 yield and weather value does not change training targets, normals or CV results", "pass"],
 ["Join cardinality", "merge(..., validate='m:1') raises on a duplicated weather key", "pass"],
 ["Simulator equality (A+B)", "Features recomputed by the API simulator for a real row equal the stored panel features", "to add after M3"]])}
{code("tests/core/test_core.py", "tests/core/test_core.py")}
{code("tests/core/test_leakage.py", "tests/core/test_leakage.py")}

<h2>A.12 Results tables to fill (copy into report Ch. 4-5)</h2>
<h3>Data funnel</h3>
{table(["Step", "Rows remaining"], blanks(["Raw records", "In scope (real seasons, 1997-2020)", "Tonne-reported crops", "Area and production present", "Area &ge; 200 ha", "Tails trimmed", "Matched to weather point", "Joined to season weather", "Series &ge; 10 years"]))}
<h3>Experiment 1 - direct yield regression (2016-2020)</h3>
{table(["Predictor", "R&sup2;", "MAE (t/ha)"], blanks(["Series mean (no weather)", "HGB identity only", "HGB identity + weather"], 2))}
<h3>Two-stage model - hold-out 2016-2020</h3>
{table(["Quantity", "Value", "95% CI"], blanks(["Anomaly MAE, baseline (a_hat = 0)", "Anomaly MAE, model", "Skill score", "Anomaly R&sup2; (out of sample)", "Yield MAE, trend only (t/ha)", "Yield MAE, two-stage (t/ha)", "Yield MAE gain (%)", "LOYO skill"], 2))}
<h3>Ablation, spatial and importance</h3>
{table(["Configuration", "Anomaly MAE", "Skill [CI]"], blanks(["Identity only", "Weather only", "Identity + weather", "District (full)", "District (subsampled to state size)", "State"], 2))}
{table(["Feature group", "MAE increase when scrambled"], blanks(["Heat", "Water", "Thermal time", "Cold", "Soil", "Atmosphere"]))}

<h2>A.13 Report chapters written by Role A</h2>
{table(["Chapter", "Content", "Source"], [
 ["4 Methodology", "Data sources and funnel, district matching, season windows, features, two-stage model, CV protocol, evaluation protocol, leakage safeguards", "config.yaml, core/, this Part"],
 ["5.1 Model results", "Data funnel table, Experiment 1, model selection, hold-out, ablation, spatial, LOYO, per-crop, importance, Rabi check", "metrics.json, filter_log.json"]])}

<h2>A.14 Role A checklist</h2>
<div class="check">[x] config.yaml filled from the real CSV; raw files untouched<br>[x] district_match_report.csv reviewed by hand; aliases committed
<br>[ ] all POWER files downloaded; units spot-checked<br>[ ] Rabi alignment verified with evidence (rabi_check sent to C)<br>[ ] filter_log.json complete and monotone
<br>[ ] Experiment 1 done<br>[ ] model chosen by CV only; hold-out opened once<br>[ ] CIs for skill, per-crop, spatial, LOYO
<br>[ ] artefacts exported, including loyo_predictions.parquet and daily/; tagged artifacts-v1<br>[x] core tests pass
<br>[ ] simulator equality test added with B<br>[ ] Chapters 4 and 5.1 written from metrics.json</div>
"""

PART_B = f"""
<h1 class="part" id="pb">Part B - Role B: Platform &amp; Documentation Engineer (Tharun Tej)</h1>
<h2>B.0 Mission and definition of done</h2>
<p>Build the API that serves every result to the interface, make sure the system can never show invented or stale numbers,
independently verify Role A's and Role C's numbers, package everything with Docker, and assemble the report and slides. Role B is the
hub of the team: Role D builds the interface on this API, and every number in the report passes through Role B's audit.</p>
<ul>
<li><code>docker compose up</code> starts the API and Role D's UI on a fresh machine.</li>
<li>All 18 endpoints work on real artefacts; <code>/api/model/status</code> reports the true state (trained / demo / training_required / error) and "pending" wherever Role C insights are missing.</li>
<li>Demo fixtures (B3) are delivered to Role C and Role D by the end of week 2.</li>
<li>Backend tests pass; <code>scripts/audit.py</code> passes on the final artefacts and insights.</li>
<li>Every number in the report and slides can be traced to metrics.json or insights.json.</li>
</ul>

<h2>B.1 Step B1 - API design (freeze in week 1)</h2>
{table(["#", "Method and path", "Input", "Returns", "Used by page"], [
 ["1", "GET /api/health", "-", "{{ok: true}}", "all"],
 ["2", "GET /api/model/status", "-", "status, detail, version, insights ready/pending", "all (banner)"],
 ["3", "GET /api/meta/options", "-", "states, crops, seasons, years", "all selectors"],
 ["4", "GET /api/meta/districts", "state", "districts with data", "selectors"],
 ["5", "GET /api/meta/features", "-", "feature_meta.json", "Explorer, Methodology"],
 ["6", "GET /api/history/yield", "state, district, crop, season", "yield, trend, anomaly by year", "Overview, Explorer"],
 ["7", "GET /api/history/weather", "state, district, season", "seasonal features by year", "Climate Explorer"],
 ["8", "POST /api/simulate", "selection + temp/rain change", "trend, estimate, anomaly, confidence", "Simulator"],
 ["9", "GET /api/compare/crops", "state, district, season, year", "anomaly and skill per crop", "Crop Comparison"],
 ["10", "GET /api/research/summary", "-", "headline test metrics, data funnel", "Overview, Research Lab"],
 ["11", "GET /api/research/ablation", "-", "ablation + Experiment 1", "Research Lab"],
 ["12", "GET /api/research/per-crop", "-", "per-crop and per-season skill with CI", "Research Lab, Comparison"],
 ["13", "GET /api/research/importance", "-", "grouped importance", "Research Lab"],
 ["14", "GET /api/research/spatial", "-", "district vs state results, LOYO", "Research Lab"],
 ["15", "GET /api/insights/summary", "-", "insights.json (scenarios, top vulnerable, drought)", "Overview, Climate Risk"],
 ["16", "GET /api/insights/scenarios", "state_name, district", "impact per crop and scenario", "Simulator, Climate Risk"],
 ["17", "GET /api/insights/vulnerability", "limit", "district ranking", "Climate Risk"],
 ["18", "GET /api/insights/curves", "crop", "response curves for one crop", "Crop Comparison"]])}
<p class="small">The "Used by page" column is the agreement with Role D: change an endpoint only together with him. Model states: <b>trained</b> (real artefacts), <b>demo</b> (fixtures, always labelled), <b>training_required</b>
(artefacts missing), <b>error</b> (artefacts failed to load). Endpoints 3-14 return HTTP 503 in the last two states.
Endpoints 15-18 return HTTP 404 with status "pending" until Role C delivers; the UI then shows "Climate insights pending".</p>

<h2>B.2 Step B2 - FastAPI backend</h2>
{code(snippet("b_state.py"))}
{code(snippet("b_main.py"))}
<h3>What-if simulator endpoint</h3>
<p>The simulator changes the season's daily weather (temperature shift, rainfall scaling), recomputes features with the same core
functions used in training, and returns the model's estimate next to the trend and the actual yield.</p>
{code(snippet("b_simulate.py"))}
<h3>Insights endpoints (reading Role C's files)</h3>
{code(snippet("b_insights.py"))}
<p class="small">Endpoints 3-7 and 9-14 are thin filters over <code>S["panel"]</code> and <code>S["metrics"]</code>; put them in
routers/meta.py, routers/history.py and routers/research.py, each calling <code>require_model()</code> first.</p>

<h2>B.3 Step B3 - Demo fixtures (so nobody is blocked)</h2>
<p>Until Role A and Role C deliver, write <code>scripts/make_demo_artifacts.py</code> that creates a tiny <code>artifacts_demo/</code>
folder with the exact contract shapes: 2 states, 3 districts, 3 crops, random but plausible values, and <b>"is_demo": true</b> in
metrics.json. Also create <code>artifacts_demo/insights/</code> with insights.json (is_demo true), scenarios.parquet,
vulnerability.csv, response_curves.json and a 3-district districts.geojson, following Sections 4.2 and 4.4. Point
<code>ARTIFACT_DIR</code> to it during development. Share the demo folder with Role C in week 2 so she can develop her scripts
against the same shapes, and run the demo API for Role D so he can build every page before the real model exists. Demo files are
never copied into the report.</p>

<h2>B.4 (moved) - React frontend</h2>
<p>The frontend now belongs to Role D (Part D). Role B's duties towards it: keep the API stable and documented
(<code>/docs</code>), run the demo API for him from week 2, review his pull requests that change API calls, and include his UI tests in CI.</p>

<h2>B.5 Step B5 - Backend tests</h2>
{code(snippet("b_test_api.py"))}
{table(["Area", "Minimum tests"], [
 ["Backend", "health; status in each of the four states; 503 when untrained; 404 \"pending\" for insights when missing; 404 on unknown selection; 422 on invalid input; simulate returns y_hat = y_trend &times; exp(a_hat); research and insights endpoints mirror their JSON files"],
 ["Contract", "Every endpoint's JSON keys equal the shapes in Section 4 (one test per endpoint), so Role D's types never break silently"],
 ["CI", "GitHub Actions (or scripts/run_all.ps1) runs pytest (core + backend + insights) and Role D's vitest on every pull request"]])}

<h2>B.6 Step B6 - Independent audit</h2>
<p>Role B owns the audit because it produced none of the numbers. It recomputes headline results from raw predictions, checks
structural guarantees, and checks Role C's insights against Role A's LOYO predictions. Extend it as A and C add results.</p>
{code(snippet("b_audit.py"))}

<h2>B.7 Step B7 - Docker and one-command run</h2>
{code(snippet("b_docker.txt"))}

<h2>B.8 Step B8 - Report assembly, slides and viva</h2>
<p>Use the department format. Each chapter has one owner who writes it from the named source; Role B assembles, keeps the style
consistent and checks every number against the audited files.</p>
{table(["Report section", "Content", "Writer", "Source"], [
 ["Abstract", "Problem, data, method, headline skill with CI, main climate finding", "B drafts, all review", "metrics.json, insights.json"],
 ["1 Introduction", "Motivation; environmental relevance (SDG 2.4, 13.1, 13.3)", "B", "Literature"],
 ["2 Literature survey", "Limits of existing work (direct regression, random splits, calendar misalignment, aggregation, units); gap", "B", "Cited papers"],
 ["3 Problem statement", "Statement (Section 1.1) and objectives", "B", "This guide"],
 ["4 Methodology", "Data, join checks, season windows, features, two-stage model, evaluation protocol", "A", "config.yaml, core/, Part A"],
 ["5.1 Model results", "Data funnel, Experiment 1, selection, hold-out, ablation, spatial, LOYO, per-crop, importance", "A", "metrics.json, filter_log.json"],
 ["5.2 Climate impact results", "Scenarios, vulnerability ranking and map, response curves, drought years", "C", "insights.json"],
 ["5.3 Software and tests", "Architecture, API, tests, audit output (B); user interface with screenshots (D)", "B + D", "Audit output, test reports, screenshots"],
 ["All figures", "Every chart and map in Ch. 4-6 and the slides", "D", "figures/make_figures.py"],
 ["6 Outcomes and remaining work", "What the results mean for adaptation; limitations; next steps", "C leads, all agree", "Results + discussion"],
 ["References", "Datasets, FAO-56, key papers, libraries", "B", "Reference list"]])}
<h3>Writing rules (everyone)</h3>
<ul>
<li>Say "suggests" unless a confidence interval supports a claim; never "proves".</li>
<li>A relative MAE reduction is not "variance explained"; use anomaly R&sup2; for that.</li>
<li>Scenario impacts are model estimates from historical weather-yield relations, not forecasts; say so every time.</li>
<li>State limitations: centroid weather, reporting noise in district statistics, no irrigation data, single test window, districts dropped by boundary changes.</li>
<li>Before submission, run audit.py and compare every number in the report with metrics.json and insights.json (checklist row by row).</li>
</ul>
<h3>Slides (12-14) and who presents</h3>
{table(["Slides", "Presenter"], [
 ["Title and team; problem and why it matters (SDGs); data sources; testing and audit", "B"],
 ["Why direct regression misleads (Experiment 1); two-stage method; features; evaluation protocol; results with CI; ablation and spatial", "A"],
 ["Climate scenarios; vulnerability map; crop response curves; drought years; conclusions", "C"],
 ["Live demo: Overview, simulator, Climate Risk map; how the UI refuses to show demo numbers as real", "D"],
 ["Limitations and next steps; thank you / questions", "all"]])}
<p class="small">Slide design (template, colours, every chart image) is done by Role D; Role B assembles the deck and checks every number.</p>
<h3>Viva preparation - questions to rehearse (all four)</h3>
<ul>
<li>Why detrend before modelling weather? (A)</li><li>How do you know there is no data leakage? (A)</li>
<li>Why is the baseline 'a_hat = 0' and what does skill mean? (A)</li><li>Is your improvement statistically significant? (A)</li>
<li>Why did some crops show negative skill? (A, C)</li><li>How can the app never show stale or invented numbers? (B)</li>
<li>Can a +2 &deg;C scenario be trusted if such seasons are rare in the training data? (C)</li>
<li>Why are some districts more vulnerable than others? (C)</li><li>How does the map get its colours, and why is that scale honest? (D)</li><li>What happens in the app when the model is missing? (B, D)</li><li>What would you add with more time? (all)</li>
</ul>

<h2>B.9 Role B checklist</h2>
<div class="check">[ ] API endpoints 1-18 and model states implemented; agreed with D<br>[ ] demo fixtures (incl. demo insights) labelled is_demo and shared with C and D
<br>[ ] demo API running for D by week 2<br>[ ] "pending" returned for missing insights
<br>[ ] backend + contract tests pass; CI runs everyone's tests<br>[ ] audit.py passes on artifacts-v1 + insights-v1<br>[ ] docker compose up works on a fresh machine
<br>[ ] Chapters 1-3 and 5.3 (backend part) written; report assembled; numbers traced to metrics.json / insights.json<br>[ ] slides assembled with D's design; viva rehearsed</div>
"""

PART_C = f"""
<h1 class="part" id="pc">Part C - Role C: Climate Impact &amp; Insights Analyst (Ritika Girish Kulkarni)</h1>
<h2>C.0 Mission and definition of done</h2>
<p>Use the trained model to answer the environmental question of the project: <b>which crops and districts lose the most yield
when seasons become warmer or drier, and does the model recognise real drought years?</b> Role C does not retrain anything; she
reads Role A's artefacts and produces <code>artifacts/insights/</code>, which Role B serves and audits and Role D shows on the map
and in the figures.</p>
<ul>
<li><code>py insights/01_scenarios.py</code> to <code>05_summary.py</code> run end to end on the tagged artefacts, no manual edits.</li>
<li>Every scenario result is marked <i>reliable</i> or not (crop skill CI above zero) and carries its out-of-training-range share.</li>
<li>Every headline insight has a confidence interval or a clearly stated limitation.</li>
<li>insights.json is complete and <code>scripts/audit.py</code> passes its Role C checks.</li>
<li>Results chapter 5.2 and discussion chapter 6 are written from insights.json; the climate slides are presented by her.</li>
</ul>
{box("<b>Why this role matters.</b> Role A shows <i>that</i> weather improves on the trend. Role C shows <i>what it means for the environment</i>: the districts and crops most exposed to warming and drought (SDG 13.1 resilience, SDG 2.4 sustainable food production). This is the main conclusion of the report and the most important viva slide.", "green")}

<h2>C.1 Inputs, outputs and timing</h2>
{table(["Step", "Reads", "Writes", "Week"], [
 ["C1 Climate scenarios", "model.joblib, panel_ui, daily/, normals, feature_meta, metrics (per_crop)", "scenarios.parquet", "5-6"],
 ["C2 Vulnerability ranking", "scenarios.parquet", "vulnerability.csv", "6"],
 ["C3 Crop response curves", "model.joblib, panel_ui", "response_curves.json", "6"],
 ["C4 Drought-year analysis", "loyo_predictions.parquet", "drought.json", "6"],
 ["C5 Insights summary", "All of the above", "insights.json (Role D then builds the map from vulnerability.csv)", "7"],
 ["C6 Writing", "insights.json, rabi_check from A", "Ch. 5.2, Ch. 6, climate slides", "7-8"]])}
<h3>Before the real model exists (weeks 1-4)</h3>
<ul>
<li>Read Sections 1-4 and Part A until you can explain the trend, the anomaly <code>a</code> and the skill score in your own words.</li>
<li>Agree with Role D which charts your chapter needs (scenario bars, map, 2-3 response curves, drought table) so his figure script is ready when your numbers are.</li>
<li>Collect evidence for the report: IMD drought years (2002, 2009, 2014, 2015), published heat thresholds for wheat and rice, and India's projected warming (IPCC AR6) to justify the +1 / +2 &deg;C scenarios.</li>
<li>Write and test the scripts below against Role B's demo artefacts (B3). When <code>artifacts-v1</code> is tagged, rerun them unchanged on the real files.</li>
</ul>
{box("The scripts in this Part are starter code. They follow the contract exactly but have not been run on real artefacts yet; testing them on the demo artefacts (week 3-5) is part of Role C's work.", "warn")}

<h2>C.2 Step C1 - Climate scenarios</h2>
<p>For every district, crop and season in 2011-2020, shift the actual daily weather (+1 &deg;C, +2 &deg;C, rain &minus;20%, rain +20%,
and the combined +2 &deg;C with &minus;20% rain), recompute all seasonal features with the <b>same core functions as training</b>,
and predict the anomaly. The impact is the change in estimated yield compared with the same season's real weather:
<b>impact_pct = 100 &times; (exp(a_hat_scenario &minus; a_hat_actual) &minus; 1)</b>. The trend cancels out, so the impact is purely the
weather effect the model learned.</p>
<ol>
<li>Features depend only on (point, season, year), so compute them once per scenario, not per crop (about 10-20 minutes in total).</li>
<li>Use <code>departures_df</code> with the training normals so p_anom, t_anom and the others are computed exactly as in training.</li>
<li>Flag rows where any feature leaves the training range (from feature_meta.json). A +2 &deg;C season may be hotter than anything the model saw; report the share.</li>
<li>Mark crops as <i>reliable</i> only when their hold-out skill CI is above zero (metrics.json per_crop).</li>
<li>Sanity check: a (0 &deg;C, 0%) scenario must give an impact of exactly 0 for every row; add this as a test.</li>
</ol>
{code(snippet("c_scenarios.py"))}

<h2>C.3 Step C2 - District vulnerability ranking</h2>
<p>Combine the crops of each district into one number: the area-weighted mean impact under the combined scenario
(+2 &deg;C, &minus;20% rain), using only reliable crops. Rank from most negative (most vulnerable) to least. Also report the main crop
and the out-of-range share, so readers can see when a ranking rests on extrapolation.</p>
{code(snippet("c_vulnerability.py"))}

<h2>C.4 Step C3 - Crop response curves</h2>
<p>Partial dependence shows how the predicted yield anomaly changes as one weather feature moves across its typical range
(5th-95th percentile), with the other features held at their observed values. Converted to percent, the curves show for example
how wheat responds to hotter seasons or how rice responds to a longer dry spell. Look for thresholds: a flat line that bends
sharply after a temperature is the non-linear heat effect described by Schlenker &amp; Roberts and Lobell et al. [5, 6].</p>
{box("If the chosen model uses weather features only (no identity codes), it is the same function for every crop and the per-crop curves differ only through each crop's weather range. Say this in the report; if crop-specific curves are needed, file an issue for Role A rather than retraining yourself.", "warn")}
{code(snippet("c_curves.py"))}

<h2>C.5 Step C4 - Drought-year analysis</h2>
<p>The single 2016-2020 hold-out contains few droughts. Role A's leave-one-year-out predictions cover 2002-2020, including the
monsoon droughts of 2002, 2009, 2014 and 2015. Compare the model's skill in Kharif drought years with normal years (with CIs) and
measure how often the model predicted a loss when the yield really fell at least 20% below trend.</p>
{code(snippet("c_drought.py"))}

<h2>C.6 Step C5 - Insights summary</h2>
<p>The last script writes insights.json, the single file the API, UI, figures, audit and report read. It records the model version
it was built on, so the audit fails if Role A retrains without the insights being rerun. Role D's map script (D4) reads
vulnerability.csv after this step.</p>
{code(snippet("c_summary.py"))}

<h2>C.7 Tests (tests/insights)</h2>
{table(["Test", "Expectation"], [
 ["Zero scenario", "A (0 &deg;C, 0%) scenario gives impact_pct == 0 for every row"],
 ["Same features as training", "For one real row, features recomputed for the base scenario equal the stored panel_ui features"],
 ["No NaN or infinite impacts", "All impact_pct values are finite"],
 ["Files agree", "insights.json top_vulnerable matches the first rows of vulnerability.csv; scenario names match"],
 ["Drought numbers", "skill_drought recomputed from loyo_predictions equals drought.json (also checked by B's audit)"]])}
{code(snippet("c_test.py"))}

<h2>C.8 Results tables to fill (copy into report Ch. 5.2)</h2>
<h3>Scenario impacts (2011-2020 baseline weather)</h3>
{table(["Scenario", "Median impact (%)", "Share out of training range"], blanks(["+1 &deg;C", "+2 &deg;C", "Rain &minus;20%", "Rain +20%", "+2 &deg;C and rain &minus;20%"], 2))}
<h3>Most vulnerable districts (+2 &deg;C, rain &minus;20%)</h3>
{table(["Rank", "District (state)", "Impact (%)", "Main crop"], [[str(i), "________", "________", "________"] for i in range(1, 11)])}
<h3>Drought years (Kharif, leave-one-year-out)</h3>
{table(["Quantity", "Value", "95% CI"], blanks(["Skill in drought years (2002, 2009, 2014, 2015)", "Skill in normal years", "Shortfall seasons detected (a_hat &lt; 0) (%)"], 2))}
<h3>Crop response thresholds</h3>
{table(["Crop", "Feature", "Value where yield starts falling", "Yield effect at 95th percentile (%)"], [["________"] * 4 for _ in range(5)])}

<h2>C.9 Report chapters written by Role C</h2>
{table(["Chapter", "Content", "Source"], [
 ["5.2 Climate impact results", "Scenario table, vulnerability map and top-10 table, response curves (2-3 figures), drought-year table; reliability and extrapolation caveats", "insights.json; figures made by Role D"],
 ["6 Outcomes and remaining work (lead)", "What the results mean for adaptation (which districts need drought-tolerant varieties, irrigation, crop-insurance priority); limitations; next steps (irrigation data, satellite phenology, CMIP6 climate projections instead of uniform shifts)", "All results; agreed with A, B and D"]])}
<h3>Writing rules for climate claims</h3>
<ul>
<li>Scenario impacts are sensitivities of the fitted model to uniform weather shifts, not climate forecasts.</li>
<li>Only crops marked <i>reliable</i> enter the ranking and the headline sentences.</li>
<li>Always quote the out-of-range share next to +2 &deg;C results.</li>
<li>Use "suggests" unless a CI supports the claim.</li>
</ul>

<h2>C.10 Role C checklist</h2>
<div class="check">[ ] Sections 1-4 and Part A understood; can explain trend, anomaly and skill<br>[ ] figure list agreed with D (week 3)
<br>[ ] drought-year and heat-threshold evidence collected with citations<br>[ ] scripts tested on demo artefacts (week 5)
<br>[ ] C1-C5 run on artifacts-v1; reliable and out-of-range flags present<br>[ ] insights.json written; tagged insights-v1
<br>[ ] insights tests pass; audit.py Role C checks pass<br>[ ] Chapters 5.2 and 6 written; climate slides rehearsed</div>
"""

PART_R = f"""
<h1 class="part" id="pd">Part D - Role D: Frontend &amp; Visualisation Engineer (Kunal)</h1>
<h2>D.0 Mission and definition of done</h2>
<p>Make the project visible. Role D builds the web interface that people actually use (six pages, the what-if simulator and the
Climate Risk map), and produces every chart and map that appears in the report and slides. The work is purely presentational by
design: Role D never computes a result, he only displays numbers that Role A and Role C produced and Role B serves and audits. That
rule is what makes the app trustworthy, and it is checked in the viva.</p>
<ul>
<li>All six pages and the Climate Risk page work on the real API; every number shown equals metrics.json or insights.json.</li>
<li>A visible banner appears whenever the model state is not 'trained'; "Climate insights pending" appears wherever Role C's files are missing; no page crashes on an API error.</li>
<li><code>figures/make_figures.py</code> regenerates every report and slide figure from the final artefacts in one command and refuses to run on demo data.</li>
<li><code>districts.geojson</code> is built from GADM and Role A's district matching and carries Role C's vulnerability values.</li>
<li>Frontend tests (Vitest) pass in CI; Role D presents the live demo in the viva.</li>
</ul>
{box("<b>Why this role matters.</b> Examiners judge a project first by what they can see. The map of vulnerable districts and the simulator are the two things people remember from the presentation, and every figure in the report comes from Role D's script, so the report can never show a chart that disagrees with the numbers.", "green")}

<h2>D.1 Inputs, outputs and timing</h2>
{table(["Step", "Reads", "Writes", "Week"], [
 ["D1 App shell, routing, API client, status banner", "Role B's API (demo first)", "frontend/src/App.tsx, api.ts, components/", "2"],
 ["D2 Six pages", "API endpoints 3-14", "frontend/src/pages/*.tsx", "2-5"],
 ["D3 What-if simulator UI", "POST /api/simulate, /api/insights/scenarios", "pages/SimulatorPage.tsx", "4-5"],
 ["D4 Map data and Climate Risk page", "GADM shapefile, data/interim/district_map.parquet, vulnerability.csv, test_predictions", "artifacts/insights/districts.geojson, pages/ClimateRisk.tsx", "2-3 (boundaries), 7 (values)"],
 ["D5 Report and slide figures", "metrics.json, filter_log.json, insights files", "figures/out/*.png", "4 (on demo), 7 (final)"],
 ["D6 UI tests, screenshots, live demo", "The running app", "tests in frontend/src, screenshots for Ch. 5.3", "5-8"]])}
<h3>Before the real model exists (weeks 1-4)</h3>
<ul>
<li>Read Sections 1, 2 and 4 until you can explain what each page shows and which file each number comes from.</li>
<li>Set up the Vite + React + TypeScript project (Section 3.2) and build all pages against Role B's demo API (B3). Demo data is labelled, so you can design freely.</li>
<li>Build the district boundaries now: they need only GADM and Role A's <code>district_map.parquet</code>, which already exists.</li>
<li>Agree the figure list with Role A (funnel, per-crop skill, ablation) and Role C (scenarios, map, response curves) by week 3.</li>
</ul>
{box("The code in this Part is starter code that follows the contract exactly. It has not been run yet; making it work on the demo API (weeks 2-5) and then on the real API is Role D's work.", "warn")}

<h2>D.2 Step D1 - App shell, API client and status banner</h2>
<p>One file talks to the API (<code>api.ts</code>); its types mirror the contract, so a changed endpoint shows up as a type error, not
as a wrong number on screen. The banner reads <code>/api/model/status</code> on every page load. The Climate Risk tab is shown
only when Role C's insights are ready.</p>
{code(snippet("d_app.tsx"))}
{code(snippet("b_api.ts").replace("// frontend/src/api.ts", "// frontend/src/api.ts  (Role D)"))}
{code(snippet("b_banner.tsx"))}

<h2>D.3 Step D2 - The six pages</h2>
{table(["Page", "Purpose", "Main visual", "Endpoints"], [
 ["Overview", "What the project found, in one screen", "Three tiles (skill with CI, hold-out rows, coverage); top 5 vulnerable districts", "10, 15"],
 ["Weather Impact Simulator", "What-if: change temperature and rain for a past season", "Sliders; trend vs estimate vs actual bars; scenario impacts for the district", "3, 4, 8, 16"],
 ["Historical Climate Explorer", "Weather of a district-season over 1997-2020", "Line chart per feature with the 1997-2015 normal as a dashed line; yield and trend below", "4, 5, 6, 7"],
 ["Crop Comparison", "Which crops in a district are weather-sensitive", "Horizontal bars of per-crop skill with CI and a zero line; response curves", "9, 12, 18"],
 ["ML Research Lab", "Experiment 1, ablation, spatial, LOYO, importance", "Bar charts with intervals; LOYO skill per year as a line", "11-14"],
 ["Methodology", "Data, pipeline, features, limits", "Pipeline diagram, feature table from feature_meta, limitations list", "5, 10"],
 ["Climate Risk (7th page)", "Which districts are most exposed to warming and drought", "India map coloured by impact + ranking table + drought summary", "15, 17"]])}
{code(snippet("d_overview.tsx"))}
<h3>Chart rules (UI and report)</h3>
<ul>
<li>One colour per meaning across the whole project: blue = Role A results (model, skill), red/blue diverging = climate impact (red = loss), grey = missing or unreliable.</li>
<li>Every bar chart of skill has a zero line and the 95% CI as an error bar; a bar without its interval is not allowed.</li>
<li>Label values on bars; axis titles carry units (t/ha, %, &deg;C); tooltips on hover in the app.</li>
<li>Never hard-code a number in JSX or in a figure; if a value is missing, show "-" or "pending".</li>
<li>Diverging map scales are symmetric around 0, so a small loss never looks like a disaster.</li>
<li>Accessibility: text contrast 4.5:1, maps and charts have an <code>aria-label</code>, colours are distinguishable by colour-blind readers (RdBu, not red/green).</li>
</ul>

<h2>D.4 Step D3 - What-if simulator UI</h2>
<p>The page lets a user pick state, district, crop, season and year, move two sliders (temperature &minus;3 to +3 &deg;C, rainfall
&minus;50 to +50%) and see the model's estimate next to the trend and the actual yield. When any recomputed feature leaves the
training range, the API returns <code>confidence: "low"</code> and the page shows a warning. Below the chart, show Role C's precomputed
scenario impacts for the same district (endpoint 16), so users see both "your season" and "the typical season".</p>
{code(snippet("b_simulator.tsx").replace("// frontend/src/pages/Simulator.tsx", "// frontend/src/pages/Simulator.tsx  (Role D)"))}

<h2>D.5 Step D4 - Map data and the Climate Risk page</h2>
<p>The map file is built in two stages. Weeks 2-3: dissolve GADM districts exactly as step A2 does, attach Role A's
<code>point_id</code> through <code>district_map.parquet</code>, and simplify the shapes so the file is small enough for the browser.
Week 7: rerun the same script after Role C's vulnerability.csv exists to add <code>impact_pct</code>, <code>rank</code> and the hold-out skill
per district. Copy the result to <code>frontend/public/districts.geojson</code> when building the app.</p>
{code(snippet("d_map_data.py"))}
{code(snippet("d_map.tsx"))}
<p class="small">Checks before showing the map: the number of districts equals the matched districts in Role A's report; districts
with no reliable crop are grey, not white; the colour bar's 0 is white; the caption states "model sensitivity, not a forecast".</p>

<h2>D.6 Step D5 - Report and slide figures</h2>
<p>All figures come from one script so they can be regenerated in a minute whenever Role A or Role C updates a number. The script
asserts that metrics.json is not demo data. Use the same colours as the app. Export PNG at 150 dpi for the report; for slides use
the same files.</p>
{code(snippet("d_figures.py"))}
{table(["Figure", "Used in", "Data source", "Owner of the numbers"], [
 ["fig1 Data funnel", "Ch. 4", "filter_log.json", "A"],
 ["fig2 Per-crop skill with CI", "Ch. 5.1, slides", "metrics.json per_crop", "A"],
 ["fig3 Ablation", "Ch. 5.1", "metrics.json ablation", "A"],
 ["fig4 Scenario impacts", "Ch. 5.2, slides", "insights.json scenarios", "C"],
 ["fig5 Vulnerability map", "Ch. 5.2, slides, poster", "districts.geojson", "C (values), D (map)"],
 ["fig6 Response curves", "Ch. 5.2", "response_curves.json", "C"],
 ["Pipeline / architecture diagram", "Ch. 4, Ch. 5.3, slides", "This guide (Figure 1)", "D"],
 ["App screenshots", "Ch. 5.3, slides", "Running app on real artefacts", "D"]])}

<h2>D.7 Step D6 - Tests, screenshots and live demo</h2>
{code(snippet("b_banner.test.tsx"))}
{code(snippet("d_tests.tsx"))}
{table(["Test", "Expectation"], [
 ["Banner", "Shown for demo, training_required, error; hidden for trained"],
 ["Selectors", "Options load from /api/meta/options; district list reloads when the state changes"],
 ["Simulator", "Posts the selection with slider values; shows trend, estimate and actual; shows the low-confidence warning; shows the API error"],
 ["Pending insights", "Climate Risk tab hidden and Overview shows 'pending' when /api/insights/* returns 404"],
 ["No hard-coded numbers", "grep in CI: no digits with a decimal point inside JSX text in pages/ (except axis limits)"]])}
<h3>Live demo script (4 minutes, viva)</h3>
<ol>
<li>Overview: read the headline skill and its confidence interval aloud; point to the top vulnerable districts.</li>
<li>Simulator: pick a Kharif rice district in a drought year (e.g. 2015), add +2 &deg;C and &minus;20% rain, explain trend vs estimate.</li>
<li>Climate Risk: hover two districts on the map; explain grey (no reliable estimate) and the "not a forecast" caption.</li>
<li>Research Lab: show the ablation chart in one sentence ("weather adds skill beyond crop and place").</li>
<li>Stop the API's artefacts (rename the folder) and reload: the banner appears and no numbers are shown - this is how the app never shows invented numbers.</li>
</ol>
<p class="small">Record a backup screen video of the demo in week 8 in case the laptop or network fails in the viva.</p>

<h2>D.8 Report sections written by Role D</h2>
{table(["Section", "Content", "Source"], [
 ["All figures in Ch. 4-6", "Generated by figures/make_figures.py; captions agreed with the chapter owner", "Artefacts"],
 ["5.3 Software (user interface part)", "Page-by-page description with screenshots, the status/banner design, accessibility choices, UI tests", "Running app, test report"],
 ["Slides design", "Template, colours, every chart image; the demo slides", "figures/out, screenshots"]])}

<h2>D.9 Role D checklist</h2>
<div class="check">[ ] Vite + React project set up; app shell, routing and api.ts done (week 2)<br>[ ] six pages working on the demo API (week 5)
<br>[ ] district boundaries built from GADM + district_map (week 3)<br>[ ] figure list agreed with A and C (week 3)
<br>[ ] simulator page with low-confidence warning and scenario panel<br>[ ] all pages and map working on the real API; banner and "pending" states checked
<br>[ ] make_figures.py produces every figure from final artefacts<br>[ ] UI tests pass in CI<br>[ ] screenshots and Ch. 5.3 UI part written; slides designed
<br>[ ] live demo rehearsed; backup video recorded</div>
"""

PART_E = f"""
<h1 class="part" id="pe">Part E - Integration and Final Submission</h1>
<h2>E.1 Full run, in order</h2>
{code('''# from the repository root, with the virtual environment active
py pipeline/01_load_crops.py
py pipeline/02_geo_match.py          # then review data/interim/district_match_report.csv
py pipeline/03_fetch_power.py        # about 45 min; safe to re-run
py pipeline/03b_imd_district.py      # IMD grids -> district-area daily rain, Tmax, Tmin
py pipeline/04_season_features.py
py pipeline/04b_imd_features.py      # IMD season + monthly timing features
py pipeline/05_build_panel.py
py pipeline/06_train.py
py pipeline/07_evaluate.py           # includes LOYO; the slowest step
py pipeline/08_export.py             # -> tag artifacts-v1           (end of Role A)
py insights/01_scenarios.py
py insights/02_vulnerability.py
py insights/03_response_curves.py
py insights/04_drought.py
py insights/05_summary.py            # -> tag insights-v1            (end of Role C)
py figures/make_map_data.py          # districts.geojson for the map  (Role D)
py figures/make_figures.py           # all report/slide figures       (Role D)
py -m pytest                         # core + backend + insights tests
cd frontend; npx vitest run; cd ..   # UI tests                       (Role D)
py scripts/audit.py                  # must print only PASS lines
docker compose up --build            # UI on http://localhost:5173, API on :8000/docs''')}
<h2>E.2 Acceptance checklist (all roles sign off)</h2>
{table(["Check", "Owner", "Done"], [
 ["Pipeline reproduces artefacts from raw data on a second laptop", "A", ""],
 ["Hold-out opened once; selection recorded in metrics.json", "A", ""],
 ["Insights reproduce from artifacts-v1 on a second laptop", "C", ""],
 ["Scenario results flagged reliable / out-of-range; caveats in the report", "C", ""],
 ["audit.py all PASS (A and C checks)", "B", ""],
 ["API serves real artefacts; status 'trained'", "B", ""],
 ["UI shows no demo banner; every page and the map work; numbers equal metrics.json and insights.json", "D", ""],
 ["All figures regenerated from the final artefacts by script", "D", ""],
 ["Report tables match metrics.json, insights.json and filter_log.json", "B (A, C, D review)", ""],
 ["Limitations section written and agreed", "C leads, A + B + D", ""],
 ["Demo and viva rehearsed with all four presenting", "A + B + C + D", ""]])}
<h2>E.3 Risks and mitigation</h2>
{table(["Risk", "Mitigation", "Owner"], [
 ["Weather download slow or interrupted", "Cache per point, retries, resume-safe script", "A"],
 ["Many districts fail to match", "Alias table, Telangana fallback, coverage reported honestly (now 1.2% of records lost)", "A"],
 ["Skill turns out &asymp; 0 or CI includes 0", "Report it honestly; it is a valid finding; emphasise per-crop and drought-year results", "A + C"],
 ["Backend, frontend or insights blocked waiting for the model", "Demo fixtures and demo API with the same contract, including demo insights (B3)", "B"],
 ["UI or figures show a number that differs from the artefacts", "UI and figure script only read values; audit + D's check of every page before submission", "D"],
 ["Model changes after insights were built", "insights.json stores model_version; audit fails if it differs; rerun insights", "C"],
 ["+2 &deg;C scenarios extrapolate beyond training data", "Out-of-range share reported; only reliable crops ranked", "C"],
 ["Report numbers drift from code", "Numbers only from metrics.json / insights.json; audit before every report version", "B"],
 ["Simulator or scenario features differ from training features", "Shared core package; equality tests for a real row", "A + B + C"]])}
"""

REFS = """
<h1 class="part" id="refs">References</h1>
<ol class="refs">
<li>Directorate of Economics and Statistics, Ministry of Agriculture and Farmers Welfare, district-wise crop area, production and yield (APY) statistics, via the India Data Portal and data.desagri.gov.in.</li>
<li>NASA Langley Research Center, POWER Project, Daily Agroclimatology API, power.larc.nasa.gov.</li>
<li>GADM, Database of Global Administrative Areas, version 4.1, gadm.org.</li>
<li>R. G. Allen, L. S. Pereira, D. Raes and M. Smith, Crop evapotranspiration - Guidelines for computing crop water requirements, FAO Irrigation and Drainage Paper 56, FAO, Rome, 1998.</li>
<li>W. Schlenker and M. J. Roberts, "Nonlinear temperature effects indicate severe damages to U.S. crop yields under climate change," PNAS, vol. 106, no. 37, pp. 15594-15598, 2009.</li>
<li>D. B. Lobell, M. B&auml;nziger, C. Magorokosho and B. Vivek, "Nonlinear heat effects on African maize as evidenced by historical yield trials," Nature Climate Change, vol. 1, pp. 42-45, 2011.</li>
<li>F. Pedregosa et al., "Scikit-learn: Machine learning in Python," JMLR, vol. 12, pp. 2825-2830, 2011.</li>
<li>United Nations, Transforming our world: the 2030 Agenda for Sustainable Development, A/RES/70/1, 2015.</li>
<li>IPCC, Climate Change 2021: The Physical Science Basis, Working Group I contribution to the Sixth Assessment Report, 2021.</li>
<li>India Meteorological Department, annual monsoon reports (drought years 2002, 2009, 2014, 2015).</li>
<li>FastAPI, React, Vite, Recharts, Vitest and GeoPandas official documentation.</li>
</ol>
"""

CSS = (SRC / "guide.css").read_text(encoding="utf-8")


def with_toc(body):
    items, n = [], 0

    def add_id(m):
        nonlocal n
        tag, attrs, text = m.group(1), m.group(2), m.group(3)
        idm = re.search(r'id="([^"]+)"', attrs)
        if idm:
            hid = idm.group(1)
        else:
            n += 1
            hid = f"h{n}"
            attrs += f' id="{hid}"'
        items.append((tag, hid, re.sub("<[^>]+>", "", text)))
        return f"<{tag}{attrs}>{text}</{tag}>"

    body = re.sub(r"<(h1|h2)([^>]*)>(.*?)</\1>", add_id, body)
    rows = "".join(f'<div class="{"l1" if t == "h1" else "l2"}"><a href="#{h}">{x}</a></div>' for t, h, x in items)
    return f'<div class="toc"><h1>Contents</h1>{rows}</div>{body}'


COMMON = [CHANGES, OVERVIEW, ROLES, SETUP, CONTRACT, TIMELINE]
DOCS = {
    "EVS_Build_Guide_Complete_v2": ("Complete Build Guide<br>All Four Roles, Step by Step",
                                    "Complete Build Guide", COMMON + [PART_A, PART_B, PART_C, PART_R, PART_E, REFS]),
    "EVS_Role_A_Data_ML_Engineer_v2": ("Build Guide - Role A<br>Data &amp; ML Engineer (Atul Dhull)",
                                       "Role A: Data &amp; ML Engineer", COMMON + [PART_A, PART_E, REFS]),
    "EVS_Role_B_Platform_Docs_Engineer_v2": ("Build Guide - Role B<br>Platform &amp; Documentation Engineer (Tharun Tej)",
                                             "Role B: Platform &amp; Documentation Engineer", COMMON + [PART_B, PART_E, REFS]),
    "EVS_Role_C_Climate_Insights_Analyst_v2": ("Build Guide - Role C<br>Climate Impact &amp; Insights Analyst (Ritika Girish Kulkarni)",
                                               "Role C: Climate Impact &amp; Insights Analyst", COMMON + [PART_C, PART_E, REFS]),
    "EVS_Role_D_Frontend_Visualisation_Engineer_v2": ("Build Guide - Role D<br>Frontend &amp; Visualisation Engineer (Kunal)",
                                                      "Role D: Frontend &amp; Visualisation Engineer", COMMON + [PART_R, PART_E, REFS]),
}

for name, (sub, short, parts) in DOCS.items():
    body = with_toc("".join(parts))
    cover = COVER.format(sub=sub, roles=ROLE_LINE, meta=META, team=TEAM)
    htm = (f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>{re.sub("&amp;", "&", short)}</title>'
           f'<style>{CSS.replace("__DOC__", re.sub("&amp;", "&", short))}</style></head>'
           f'<body>{cover}{body}</body></html>')
    hp = SRC / f"{name}.html"
    hp.write_text(htm, encoding="utf-8")
    pdf = OUT / f"{name}.pdf"
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf}", hp.as_uri()], check=True, capture_output=True, timeout=240)
    print(name, pdf.stat().st_size // 1024, "KB")
