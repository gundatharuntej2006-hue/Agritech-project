## Abstract

<!-- Writer: Role B (Tharun) drafts, all four review. Numbers are placeholders filled by
     scripts/build_report.py from artifacts/metrics.json and insights.json - never type a number here.
     After the real run, finish the two sentences marked TODO with "suggests" unless the CI supports more. -->

Year-to-year changes in Indian crop yields are driven partly by the weather a season actually experienced
and partly by slow changes in technology, inputs and crop area. Separating the two matters for
environmental planning: only the weather-driven part tells us how exposed a district is to a warmer or
drier climate. This project builds a district-level panel of {{metrics:data.series_ge_min_years:int}}
crop-season-year records ({{metrics:data.districts:int}} districts, {{metrics:data.crops:int}} crops,
{{metrics:data.states:int}} states/UTs) from government crop statistics ({{metrics:years.start}}-{{metrics:years.end}}),
joined to NASA POWER daily weather and IMD gridded rainfall and temperature.

We use a two-stage model. A rolling trend, fitted only on earlier years, gives each district-crop series
its expected yield; a machine-learning model then predicts the log deviation from that trend from
seasonal weather features. The model is selected by time-ordered cross-validation on years up to
{{metrics:years.train_end}} and evaluated once on later years against a trend-only baseline. On
{{metrics:test.rows:int}} hold-out records the weather model's skill (reduction in mean absolute anomaly
error relative to the baseline) is {{metrics:test.skill:pct}} (95% district-cluster bootstrap interval
{{metrics:test.skill_ci_district:ci_pct}}); leave-one-year-out evaluation gives {{metrics:loyo.skill:pct}}
({{metrics:loyo.ci:ci_pct}}). TODO(B, after the real run): one sentence on what this interval suggests.

Applying the model to historical weather shifted by +2 °C with 20% less rainfall gives a median
model-estimated yield change of {{insights:scenarios[name=T+2,P-20].median_impact_pct:pct_value_signed}}
across crops with reliable skill; {{insights:top_vulnerable.0.district}} ({{insights:top_vulnerable.0.state}})
ranks as the most exposed district. In the designated monsoon drought years the model's skill is
{{insights:drought.skill_drought:pct}} against {{insights:drought.skill_normal:pct}} in other years.
These are model estimates from historical weather-yield relations, not forecasts. TODO(C, after the real
run): one sentence on the main climate finding. Results are served by a tested web application whose
every number is recomputed by an independent audit.

**Keywords:** crop yield, weather anomaly, climate vulnerability, India, machine learning, SDG 2.4, SDG 13
