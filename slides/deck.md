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

- Most of the change in a district's yield over two decades is technology - varieties, irrigation, inputs.
- Only the deviation from that trend carries the weather signal - and that is what tells us exposure to
  a warmer, drier climate.
- **Question:** given the weather a season actually had, how much better can we estimate yield than the
  district's own trend - and which crops and districts are most exposed?
- Why it matters: SDG 2.4 (sustainable food production), SDG 13.1 (resilience to climate hazards),
  SDG 13.3 (climate awareness).

Notes: Stress that we measure weather against a trend baseline, not raw yield - this is the idea Atul
develops next. Keep to 60 seconds.

---

## Slide 3 - Data: {{metrics:data.series_ge_min_years:int}} district-crop-season-year records

- Crop statistics: DES / Ministry of Agriculture district-wise area, production and yield,
  {{metrics:years.start}}-{{metrics:years.end}}.
- Weather: NASA POWER daily (temperature, rain, humidity, wind, radiation, soil wetness) and IMD gridded
  rainfall (0.25°) and temperature (1°) averaged over district boundaries (GADM 4.1).
- After every quality filter: {{metrics:data.districts:int}} districts, {{metrics:data.crops:int}} crops,
  {{metrics:data.states:int}} states/UTs, {{metrics:data.series:int}} district-crop-season series.
- Data funnel from {{metrics:data.raw:int}} raw records - every step is logged and audited.

Notes: Figure: fig1_funnel.png (data funnel from filter_log.json, Role D). Mention that crops reported in bales or
nuts are excluded and every district name match was checked by hand.

---

<!-- Slides 4-7: Atul's final text (slides/role_a_slides_4-7.md on the atul branch). -->

## Slide 4 - Why direct regression misleads (Experiment 1) - Atul

- Predicting raw yield looks excellent: R² {{metrics:experiment1.identity_weather.r2:f3}} with crop, season and state codes plus weather.
- But each series' own average yield already reaches R² {{metrics:experiment1.series_mean.r2:f3}},
  and the codes alone {{metrics:experiment1.identity_only.r2:f3}} - the high score measures *which* district and crop, not weather.
- So we measure weather against each series' own trend, on {{metrics:experiment1.rows:int}} hold-out records.

Notes: Adding weather does not beat the plain series average. That is why we use the two-stage design.

---

## Slide 5 - Two-stage method and features - Atul

- **Stage 1 - trend:** 0.3 × Theil-Sen line + 0.7 × mean of the last 3 years, using only earlier years.
- **Stage 2 - weather anomaly:** model predicts ln(yield / trend) from seasonal weather; ŷ = trend × exp(â).
- Inputs: NASA POWER and IMD gridded weather, monthly timing of rain and heat, crop/season/state codes;
  anomalies are departures from training-period normals.
- Chosen by time-ordered CV on training years: random forest (`{{metrics:selection.model}}`), feature set
  `{{metrics:selection.feature_set}}`, predictions shrunk by {{metrics:selection.shrink}}.

Notes: Shrinking helps because the weather signal is weak; full-size predictions carry noise.

---

## Slide 6 - Evaluation protocol - Atul

- Train and choose everything on {{metrics:years.start}}-{{metrics:years.train_end}}; test once on the later years up to {{metrics:years.end}}.
- Baseline = trend only. **Skill** = 1 − MAE(model) / MAE(trend) on the log anomaly.
- Intervals: {{metrics:protocol.ci}}.
- Robustness: leave-one-year-out, ablation (codes only / weather only / both), grouped feature importance,
  state-level panel vs district panel.
- Earlier versions v1 and v2 were also tested once; all results are kept and the final model is the one CV chose.

Notes: Stress that the test years were never used to choose the model.

---

## Slide 7 - Results with confidence intervals - Atul

- Hold-out skill **{{metrics:test.skill:pct2}}** ({{metrics:test.skill_ci_district:ci_pct2}}) on {{metrics:test.rows:int}} records;
  leave-one-year-out **{{metrics:loyo.skill:pct2}}** ({{metrics:loyo.ci:ci_pct2}}).
- Small but above zero: weather *suggests* a real, modest improvement over the trend.
- Anomaly R² {{metrics:test.r2_anomaly:f4}} (just below zero): it lowers the typical error but explains little year-to-year variance.
- Ablation: codes only {{metrics:ablation[set=identity_only].skill:pct2_signed}}, weather only
  {{metrics:ablation[set=weather_only].skill:pct2_signed}}, both {{metrics:ablation[set=identity_weather].skill:pct2_signed}} - the skill comes from weather.
- State-level panel {{metrics:spatial.state.skill:pct2}} ({{metrics:spatial.state.ci:ci_pct2}}) vs size-matched district panel {{metrics:spatial.district_subsampled.skill_mean:pct2}}: clearer when district noise averages out.

Notes: Figures: fig2_per_crop.png and fig3_ablation.png. Reliable crops include rice, maize and groundnut; wheat and
Summer-season crops are not. Never say "explains X% of variance".

---

## Slide 8 - Climate scenarios - Ritika

<!-- Draft by B from Ch. 5.2 - Ritika to confirm. -->

- Historical 2011-2020 weather shifted uniformly; the model re-predicts every reliable district-crop-season.
- Median yield change: +1 °C {{insights:scenarios[name=T+1].median_impact_pct:pct_value_signed}},
  +2 °C {{insights:scenarios[name=T+2].median_impact_pct:pct_value_signed}},
  −20% rain {{insights:scenarios[name=P-20].median_impact_pct:pct_value_signed}},
  +20% rain {{insights:scenarios[name=P+20].median_impact_pct:pct_value_signed}},
  +2 °C & −20% rain **{{insights:scenarios[name=T+2,P-20].median_impact_pct:pct_value_signed}}**.
- At +2 °C, {{insights:scenarios[name=T+2].share_out_of_range:pct}} of seasons fall outside the training range.
- Model estimates from historical weather-yield relations, **not forecasts**.

Notes: Figure: fig4_scenarios.png.

---

## Slide 9 - Vulnerability map - Ritika

<!-- Draft by B from Ch. 5.2 - Ritika to confirm. -->

- Districts ranked by area-weighted modelled change under +2 °C and −20% rainfall.
- Most exposed: {{insights:top_vulnerable.0.district}} ({{insights:top_vulnerable.0.state}}, {{insights:top_vulnerable.0.impact_pct:pct_value_signed}}),
  {{insights:top_vulnerable.1.district}} ({{insights:top_vulnerable.1.impact_pct:pct_value_signed}}),
  {{insights:top_vulnerable.2.district}} ({{insights:top_vulnerable.2.impact_pct:pct_value_signed}}) - main crop {{insights:top_vulnerable.0.main_crop}}.
- Grey districts: no crop with reliable skill.

Notes: Figure: fig5_map.png. Mention crop mix and out-of-range share differ between districts.

---

## Slide 10 - Crop response curves; drought years - Ritika

<!-- Draft by B from Ch. 5.2 - Ritika to confirm. -->

- Response curves for crops with reliable skill are nearly flat over their observed range - small next to the
  scenario effects, because a curve moves one input while the scenarios move all weather together.
- Kharif drought years: skill {{insights:drought.skill_drought:pct_signed}} ({{insights:drought.ci_drought:ci_pct}})
  vs other years {{insights:drought.skill_normal:pct_signed}} ({{insights:drought.ci_normal:ci_pct}}) - intervals overlap.
- Observed shortfalls of 20%+ detected: {{insights:drought.shortfall_hit_rate:pct}}.

Notes: Figure: fig6_curves.png.

---

## Slide 11 - Live app demonstration - Kunal

- Overview displays hold-out weather skill and the confidence interval.
- Weather Simulator compares a historical crop season with a user-selected weather change.
- Climate Risk maps model-estimated yield sensitivity by district.

Notes: Visual: report/screenshots/climate_risk.png. Demo order and timing: report/viva_role_d.md;
backup recording figures/out/role_d_viva.webm.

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
- A single hold-out window (the years after {{metrics:years.train_end}}); scenario impacts are model estimates
  from historical weather-yield relations, not forecasts.
- Next steps: irrigation share, sowing-date information, finer weather data, more recent years.

Notes: Each presenter adds one limitation of their own part (A: test window; C: out-of-range share of the
+2 °C scenario; D: map boundaries).

---

## Slide 14 - Thank you - questions

Atul Dhull · Tharun Tej · Ritika Girish Kulkarni · Kunal - guide Prof. Niranjanamurthy M.

Code, artefacts and audit: github.com/gundatharuntej2006-hue/Agritech-project (tags artifacts-v1.2, insights-v1.2.1).

Notes: Keep the app open on the Overview page for questions.
