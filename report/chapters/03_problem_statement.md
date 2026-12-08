## 3. Problem statement and objectives

<!-- Writer: Role B (Tharun). Source: Build Guide v2.1, Section 1.1. -->

### 3.1 Problem statement

> Given the weather a cropping season actually experienced, how much better can a district's crop yield be
> estimated than by extrapolating that district's own historical yield trend - and which crops and
> districts are most exposed to a warmer, drier climate?

### 3.2 Objectives

1. **Build a leak-free panel.** Combine district-wise crop area, production and yield statistics with
   daily weather (NASA POWER and IMD gridded data) into one district-crop-season-year table, logging how
   many records every filter removes.
2. **Separate trend from weather.** For each district-crop-season series, estimate the expected yield from
   earlier years only, and express each season as a log anomaly from that trend.
3. **Measure the value of weather honestly.** Predict the anomaly from seasonal weather features with a
   model chosen on training years only, and report its skill against the trend-only baseline on later
   years, with a 95% confidence interval, an ablation, a spatial comparison and leave-one-year-out tests.
4. **Estimate climate exposure.** Use the trained model to estimate yield changes under warming and
   rainfall scenarios, rank districts by vulnerability, describe crop response curves and check how the
   model behaves in observed drought years.
5. **Make the results usable and verifiable.** Serve the results in a web application that can never show
   invented or stale numbers, and verify every reported number with an independent audit.

### 3.3 Scope

- Crop years 1997-2020; Kharif, Rabi and other real seasons; tonne-reported crops; district series with at
  least the minimum number of years set in `config/config.yaml`.
- The model estimates the weather-driven deviation from trend. It does not forecast future yields or
  include irrigation, prices or management, and scenario results are model estimates from historical
  weather-yield relations.

### 3.4 Success criteria

- The skill against the trend-only baseline is reported with its confidence interval; claims say
  "suggests" unless the interval supports more.
- The climate results use only crops whose skill interval is above zero, and report the share of
  scenario seasons that fall outside the training range.
- `scripts/audit.py` passes on the final artefacts, and every number in this report is traced to
  `metrics.json` or `insights.json` (appendix).
