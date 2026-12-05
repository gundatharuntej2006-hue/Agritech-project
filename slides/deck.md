<!-- Slide deck content (guide B8: 12-14 slides). Role B assembles and checks numbers, Role D designs
     (template, colours, every chart image from figures/out/), each presenter writes their own slides.
     Numbers are placeholders: py scripts/build_report.py --slides fills them from the audited artefacts.
     Speaker notes are under "Notes:". -->

# Deck outline

| # | Slide | Presenter | Content source |
|---|---|---|---|
| 1 | Title and team | B | - |
| 2 | Problem and why it matters (SDGs) | B | Ch. 1, 3 |
| 3 | Data sources and the panel | B | filter_log.json |
| 4 | Why direct regression misleads (Experiment 1) | A | metrics.json experiment1 |
| 5 | Two-stage method and features | A | Ch. 4 |
| 6 | Evaluation protocol | A | Ch. 4 |
| 7 | Results with CI; ablation and spatial | A | metrics.json, fig2 |
| 8 | Climate scenarios | C | insights.json, fig4 |
| 9 | Vulnerability map | C | fig5 |
| 10 | Crop response curves; drought years | C | fig6, drought |
| 11 | Live demo: Overview, simulator, Climate Risk map | D | running app |
| 12 | Testing and audit: why every number can be trusted | B | audit output |
| 13 | Limitations and next steps | all | Ch. 6 |
| 14 | Thank you / questions | all | - |

---

## Slide 1 - ML-Based Weather Impact Analysis for Agriculture

BAIP508 Environmental Science Project - Dept. of AI & ML, BMSIT&M (batch 5A/A10)
Guide: Prof. Niranjanamurthy M.

- Atul Dhull - Data & ML
- Tharun Tej - Platform & documentation
- Ritika Girish Kulkarni - Climate impact & insights
- Kunal - Frontend & figures

Notes: Introduce the team in role order; each person presents their own part.

---

## Slide 2 - The problem: how much does the weather change a district's harvest?

- Most of the change in a district's yield over 25 years is technology - varieties, irrigation, inputs.
- Only the deviation from that trend carries the weather signal - and that is what tells us exposure to
  a warmer, drier climate.
- **Question:** given the weather a season actually had, how much better can we estimate yield than the
  district's own trend - and which crops and districts are most exposed?
- Why it matters: SDG 2.4 (sustainable food production), SDG 13.1 (resilience to climate hazards),
  SDG 13.3 (climate awareness).

Notes: Stress that we measure weather against a trend baseline, not raw yield - this is the idea Atul
develops next. Keep to 60 seconds.

---

## Slide 3 - Data: {{metrics:data.series_ge_min_years:int}} district-crop-season records

- Crop statistics: DES / Ministry of Agriculture district-wise area, production and yield,
  {{metrics:years.start}}-{{metrics:years.end}}.
- Weather: NASA POWER daily (temperature, rain, humidity, wind, radiation, soil wetness) and IMD gridded
  rainfall (0.25°) and temperature (1°) averaged over district boundaries (GADM 4.1).
- After every quality filter: {{metrics:data.districts:int}} districts, {{metrics:data.crops:int}} crops,
  {{metrics:data.states:int}} states/UTs, {{metrics:data.series:int}} district-crop-season series.
- Data funnel from {{metrics:data.raw:int}} raw records - every step is logged and audited.

Notes: Figure: data funnel bar chart from filter_log.json (Role D). Mention that crops reported in bales or
nuts are excluded and every district name match was checked by hand.

---

## Slide 12 - Testing and audit: every number on these slides is checked

- **Independent audit** (`scripts/audit.py`): recomputes the headline skill, its interval, per-crop skill,
  LOYO, drought skill and the vulnerability ranking from the raw prediction files -
  {{audit:passed}} of {{audit:total}} checks passed on the final artefacts.
- **Automated tests:** {{tests:passed}} tests (pipeline core, API, insights) plus frontend tests, run
  on every pull request in GitHub Actions.
- **The app cannot show invented or stale numbers:** four model states (trained / demo /
  training_required / error); demo data always labelled; climate insights only shown if built on the
  loaded model version.
- **Same code for training and the simulator:** a zero weather change reproduces the stored prediction
  exactly.
- One command: `docker compose up`.

Notes: If asked "how do you know the numbers are right?": the audit recomputes them from the raw
predictions, and the report itself is generated from metrics.json and insights.json - nobody types a
result. Show the audit output in the terminal if time allows.

---

## Slide 13 - Limitations and next steps (all)

- Weather at one point per district (POWER) and district-area averages (IMD); no irrigation data.
- Reporting noise in district statistics; districts dropped by boundary changes.
- A single hold-out window ({{metrics:years.train_end}} onwards); scenario impacts are model estimates
  from historical weather-yield relations, not forecasts.
- Next steps: irrigation share, sowing-date information, finer weather data, more recent years.

Notes: Each presenter adds one limitation of their own part (A: test window; C: out-of-range share of the
+2 °C scenario; D: map boundaries).
