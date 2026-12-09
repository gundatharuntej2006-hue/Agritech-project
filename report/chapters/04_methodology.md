## 4. Methodology

<!-- Writer: Role A (Atul). Every result is a placeholder filled by scripts/build_report.py from
     artifacts/metrics.json (artifacts-v1.2, model 3.0.0). Numbers typed here are method settings from
     config/config.yaml and core/, not results. -->

### 4.1 Data sources

| Source | What we use | Resolution |
| --- | --- | --- |
| DES district-wise crop statistics (India Data Portal APY file) [16] | Area (ha) and production (t) by state, district, crop, season and crop year, {{metrics:years.start}}–{{metrics:years.end}} | District |
| NASA POWER daily [15] | Mean, maximum and minimum temperature, corrected precipitation, relative humidity, wind speed, solar radiation, root-zone soil wetness | Point at the district centroid |
| IMD gridded daily data [7], [8], [25] | Rainfall (0.25°) and maximum and minimum temperature (1°) | Averaged over each district polygon |
| GADM 4.1 [17] | District boundaries and centroids | District |

Yield is production divided by area (t/ha). All thresholds live in one configuration file, so every
script uses the same values.

### 4.2 Cleaning and the district panel

The crop file is filtered in a fixed order and every step is logged (Figure 1, Section 5.1). We keep the
six real seasons and drop the "Total" rows, which double-count. Crops reported in bales or nuts (cotton,
jute, mesta, sannhemp, coconut, arecanut) are excluded so that every yield is in tonnes per hectare. Rows
need both area and production, at least 200 ha planted, and a yield inside the 0.5–99.5% range for their
crop.

District names in the crop file are matched to GADM districts by state and by Jaro–Winkler similarity
(threshold 0.84), with old state names mapped to current ones and every match checked by hand. Each
crop–season series must have at least 10 years of data. The panel keeps
{{metrics:data.series_ge_min_years:int}} district–crop–season–year records in {{metrics:data.series:int}} district–crop–season
series, covering {{metrics:data.districts:int}} districts, {{metrics:data.crops:int}} crops and
{{metrics:data.states:int}} states and union territories.

Each crop year Y is linked to the weather window of its season:

| Season | Weather window |
| --- | --- |
| Kharif | June–October of Y |
| Rabi | November of Y – March of Y+1 |
| Summer | March–June of Y |
| Autumn | September–December of Y |
| Winter | October of Y – January of Y+1 |
| Whole Year | June of Y – May of Y+1 (assumption) |

We checked the Rabi alignment on {{metrics:rabi_check.rows:int}} training records. With the window
November Y – March Y+1, the yield anomaly correlates negatively with the season's temperature anomaly
({{metrics:rabi_check.corr_a_t_anom_NovY_MarY1:f3}}), as expected for a winter crop. With the window
shifted one year earlier, the correlation turns positive ({{metrics:rabi_check.corr_a_t_anom_NovY-1_MarY:f3}}).
The data therefore support the alignment we use.

### 4.3 Weather features

For every district, season and year we summarise the daily weather in the season window.

- **NASA POWER (25 features):** mean, maximum, minimum and 95th-percentile maximum temperature; diurnal
  range; total rain; rainy days (≥ 1 mm); heavy-rain days (≥ 50 mm); longest dry spell; variability of
  monthly rain; growing degree days (base 10 °C, capped at 30 °C); extreme degree days above 30 °C; heat
  days (maximum > 35 °C); cold nights (minimum < 10 °C); humidity; wind; solar radiation; FAO-56
  reference evapotranspiration [1]; water balance (rain minus evapotranspiration); and soil wetness.
- **IMD (11 features):** total rain, rainy days (≥ 2.5 mm), heavy-rain days (≥ 64.5 mm), longest dry
  spell, rain variability, mean maximum and minimum temperature, extreme degree days above 30 °C, heat
  days, and rain and temperature departures. IMD rain is the mean of all grid cells inside the district
  polygon. Temperature is an inverse-distance mean of cells within 0.75° of it.
- **Timing (10 features):** for each of the first five months of the window, the IMD rain departure
  (scaled by the normal) and the maximum-temperature departure. These features capture *when* a dry or
  hot spell happened, not only how much.

Departures (anomalies) compare a season with its own district normal. Normals are means over training
years only ({{metrics:years.start}}–{{metrics:years.train_end}}), so no information from the test years
enters the features.

The model also receives integer codes for crop, season and state. These codes let the anomaly model
learn, for example, that rice and wheat react differently to the same heat.

### 4.4 Two-stage model

**Why two stages.** Raw yield is dominated by which district and crop a record belongs to and by slow
technological change. A model that predicts raw yield scores a high R² without learning anything about
weather (Experiment 1, Section 5.1). We therefore separate the trend from the weather signal, as is standard in statistical crop–climate
studies [3].

**Stage 1: trend.** For each series and year t, the expected yield is

  trend(t) = 0.3 × Theil–Sen line [9], [10] through the earlier years + 0.7 × mean of the last 3 known years,

with the line limited to 0.3–3 times the series mean. Only years before t are used: the trend is
*rolling-origin*, so it never sees the year it predicts. A trend needs at least 5 earlier years, so the
first years of each series are not scored. The blend weights were chosen on {{metrics:years.train_end}}
and earlier years only.

**Stage 2: weather anomaly.** The target is the log anomaly a = ln(yield / trend). A machine-learning
model predicts â from the weather features. The estimated yield is ŷ = trend × exp(â). The trend-only
baseline is â = 0.

**Candidates and selection.** We compared ridge regression [20], a random forest [19] and gradient boosting [22] with
an absolute-error loss (scikit-learn [13]) on five feature sets. The sets ran from 19 POWER features up to POWER + IMD + timing
with the crop, season and state codes. Because the weather signal is weak, predictions are also
multiplied by a shrink factor k ∈ {0.25, 0.5, 0.75, 1}. Shrinking predictions towards zero lowers the
error when much of what a model learns is noise. Every combination was scored by time-ordered
cross-validation [11] with three expanding folds (train to 2006 and test 2007–09; to 2009 and test 2010–12;
to 2012 and test 2013–15). Missing values were filled with fold medians, and the target was winsorised at
the fold's 1st and 99th percentiles. The combination with the lowest mean absolute error was chosen:
a **random forest** (`{{metrics:selection.model}}`) on feature set `{{metrics:selection.feature_set}}` with
k = {{metrics:selection.shrink}}. It was then refitted on all training years.

### 4.5 Evaluation protocol

- **Single hold-out.** All choices use data up to {{metrics:years.train_end}}. The model is tested once
  on the later years up to {{metrics:years.end}}. Two earlier versions (v1: Theil–Sen trend without
  shrink; v2: blended trend with shrink) were also each evaluated once on these years, before the IMD and
  timing features were added. Every change was chosen on training data only, and all three results are
  kept on record. The final model is the one cross-validation preferred, not the one with the best test
  score.
- **Skill.** skill = 1 − MAE(model) / MAE(trend only), measured on the log anomaly. A positive skill means
  the weather model is closer to the observed yield than the trend alone. Skill is a relative error
  reduction, not the share of variance explained; for that we report the anomaly R².
- **Confidence intervals.** {{metrics:protocol.ci}} [18]. Resampling whole districts respects the correlation
  between crops and years within a district.
- **Reliable crops.** A crop counts as reliable when the lower end of its interval is above zero. Only
  reliable crops enter the climate scenarios (Section 5.2).
- **Robustness checks.**
  - *Leave-one-year-out (LOYO)* for 2002–2020: the trend, normals and model are refitted without year t,
    and year t is predicted.
  - *Ablation*: the chosen model retrained with identity codes only, weather only, or both.
  - *Grouped permutation importance*: the error increase when all features of one group (heat, cold,
    water, thermal time, soil, atmosphere, timing) are scrambled together.
  - *Spatial scale*: the same method on a state-level panel (district data aggregated by area), compared
    with district models trained on random subsamples of the same size.
- **Experiment 1.** A direct regression of raw yield on identity codes and weather, on the same hold-out
  rows. It shows why raw-yield R² is misleading.

### 4.6 Assumptions

District statistics carry reporting noise and boundary changes. The data contain no irrigation or
planting-date information. Season windows are fixed calendar months. POWER weather is a centroid value,
while IMD weather is a district average. All results are estimates of association from historical data.
