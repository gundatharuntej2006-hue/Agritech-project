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
| 7 | Hold-out results and spatial evaluation | A | metrics.json, fig2 |
| 7A | Feature-set ablation | A | metrics.json, fig3 |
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

- District crop area, production and yield from DES, {{metrics:years.start}}–{{metrics:years.end}}.
- Daily NASA POWER weather and gridded IMD rainfall and temperature matched to GADM districts.
- Final panel: {{metrics:data.districts:int}} districts, {{metrics:data.crops:int}} crops,
  {{metrics:data.states:int}} states and union territories.

Notes: Figure: fig1_funnel.png. Trace the funnel from {{metrics:data.raw:int}} raw records to
{{metrics:data.series:int}} district-crop-season series. IMD grids are 0.25° for rain and 1° for temperature.
The pipeline excludes crops reported in bales or nuts and checks district name matches.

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

## Slide 7 - Hold-out results and spatial evaluation - Atul

- **Hold-out skill {{metrics:test.skill:pct2}}** on {{metrics:test.rows:int}} records. 95% CI {{metrics:test.skill_ci_district:ci_pct2}}.
- **Leave-one-year-out skill {{metrics:loyo.skill:pct2}}.** 95% CI {{metrics:loyo.ci:ci_pct2}}.
- **Anomaly R² {{metrics:test.r2_anomaly:f4}}.** Typical error fell, while explained variation remained near zero.
- **State panel {{metrics:spatial.state.skill:pct2}}** (95% CI {{metrics:spatial.state.ci:ci_pct2}}). Size-matched district mean {{metrics:spatial.district_subsampled.skill_mean:pct2}}.

Notes: Figure: fig2_per_crop.png. The confidence interval supports a modest improvement over the trend.
Rice, maize and groundnut gain, with intervals above zero. Wheat's interval includes zero; Summer crops are
worse than the trend (interval below zero). Never say "explains X% of variance".

---

## Slide 7A - Feature-set ablation - Atul

![](../../figures/out/fig3_ablation.png)

Notes: Figure 3 shows hold-out weather skill by feature set with 95% confidence intervals.
Identity codes alone produce {{metrics:ablation[set=identity_only].skill:pct2_signed}} skill.
Weather alone produces {{metrics:ablation[set=weather_only].skill:pct2_signed}} and the combined model produces
{{metrics:ablation[set=identity_weather].skill:pct2_signed}}. Both weather models improve on the trend baseline.
The intervals overlap, so the comparison does not establish a difference between the two weather models.
Say aloud: the codes alone add nothing, so the skill comes from weather.

---

## Slide 8 - Climate scenarios - Ritika

- Uniform shifts to weather from the {{insights:baseline_years.0}}–{{insights:baseline_years.1}} crop years.
- Median yield changes for +1 °C ({{insights:scenarios[name=T+1].median_impact_pct:pct_value2_signed}}),
  +2 °C ({{insights:scenarios[name=T+2].median_impact_pct:pct_value2_signed}}),
  −20% rain ({{insights:scenarios[name=P-20].median_impact_pct:pct_value2_signed}}),
  +20% rain ({{insights:scenarios[name=P+20].median_impact_pct:pct_value2_signed}}),
  and +2 °C with −20% rain (**{{insights:scenarios[name=T+2,P-20].median_impact_pct:pct_value2_signed}}**).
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

- **Independent audit:** {{audit:passed}} of {{audit:total}} checks passed on the final artefacts.
- **Automated tests:** {{tests:passed}} pipeline, API and insights tests. Frontend tests also run in CI.
- **Model status:** The app labels demo data and checks that climate insights match the loaded model.
- **Simulator:** A zero weather adjustment reproduces the stored prediction.

Notes: Walk through the four app states if asked. The audit recomputes skill, confidence intervals,
drought results and district rankings. The report reads metrics.json and insights.json. Start the
integrated app with `docker compose up`.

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
