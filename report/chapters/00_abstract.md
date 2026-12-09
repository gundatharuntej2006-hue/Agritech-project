## Abstract

<!-- Writer: Role B (Tharun) drafts, all four review. Numbers are placeholders filled by
     scripts/build_report.py from artifacts/metrics.json and insights.json - never type a number here.
     Final wording written against artifacts-v1.2 + insights-v1.2.1; the climate sentence was drafted by B
     from Ch. 5.2 - Ritika (C) to confirm. If a later release changes the sign of an interval, rewrite. -->

Year-to-year changes in Indian crop yields are driven partly by the weather a season actually experienced
and partly by slow changes in technology, inputs and crop area. Separating the two matters for
environmental planning: only the weather-driven part tells us how exposed a district is to a warmer or
drier climate. This project builds a district-level panel of {{metrics:data.series_ge_min_years:int}}
district-crop-season-year records ({{metrics:data.districts:int}} districts, {{metrics:data.crops:int}} crops,
{{metrics:data.states:int}} states/UTs) from government crop statistics ({{metrics:years.start}}-{{metrics:years.end}}),
joined to NASA POWER daily weather and IMD gridded rainfall and temperature.

We use a two-stage model. A rolling trend, fitted only on earlier years, gives each district-crop series
its expected yield; a machine-learning model then predicts the log deviation from that trend from
seasonal weather features. The model is selected by time-ordered cross-validation on years up to
{{metrics:years.train_end}} and evaluated once on later years against a trend-only baseline. On
{{metrics:test.rows:int}} hold-out records the weather model's skill (reduction in mean absolute anomaly
error relative to the baseline) is {{metrics:test.skill:pct2}} (95% district-cluster bootstrap interval
{{metrics:test.skill_ci_district:ci_pct2}}); leave-one-year-out evaluation gives {{metrics:loyo.skill:pct2}}
({{metrics:loyo.ci:ci_pct2}}). Both intervals lie above zero, which suggests that the season's weather
carries a real but small signal beyond each district's own trend; the anomaly R² of
{{metrics:test.r2_anomaly:f4}}, just below zero, shows that it explains almost none of the year-to-year
scatter in district yields.

Applying the model to historical weather shifted by +2 °C with 20% less rainfall gives a median
model-estimated yield change of {{insights:scenarios[name=T+2,P-20].median_impact_pct:pct_value2_signed}}
across crops with reliable skill; {{insights:top_vulnerable.0.district}} ({{insights:top_vulnerable.0.state}})
ranks as the most exposed district. In these simulations warming accounts for most of the estimated
loss, while a 20% change in rainfall alone moves the median little; the +2 °C results rely partly on
extrapolation, with {{insights:scenarios[name=T+2,P-20].share_out_of_range:pct}} of seasons outside the training
range. In Kharif leave-one-year-out evaluation, skill in the designated monsoon drought years
({{insights:drought.skill_drought:pct}}) and in the other Kharif years ({{insights:drought.skill_normal:pct}})
has overlapping intervals. These are model estimates from
historical weather-yield relations, not forecasts. Results are served by a tested web application, and
the headline numbers are recomputed from the raw predictions by an independent audit.

**Keywords:** crop yield, weather anomaly, climate vulnerability, India, machine learning, SDG 2.4, SDG 13
