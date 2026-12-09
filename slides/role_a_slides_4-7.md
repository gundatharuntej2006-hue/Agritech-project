<!-- Role A (Atul): final text for slides 4-7. Tharun: replace slides 4-7 in slides/deck.md with this.
     Checked with scripts/build_report.py --slides on artifacts-v1.2 (every placeholder resolves). -->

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
