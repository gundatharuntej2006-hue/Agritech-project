## 5.1 Model results

<!-- Writer: Role A (Atul). All numbers are placeholders from artifacts/metrics.json (artifacts-v1.2,
     model 3.0.0). Wording follows the B8 rules: "suggests" unless an interval supports the claim. -->

### 5.1.1 Data retained

Of {{metrics:data.raw:int}} raw crop records, {{metrics:data.series_ge_min_years:int}} pass every filter
(Figure 1). The largest loss is the 200 ha minimum area: very small plantings give unstable yields.
Matching districts to weather loses few records ({{metrics:data.tails_trimmed:int}} →
{{metrics:data.matched_weather:int}}).

![Figure 1. Crop records remaining after each step of the data pipeline.](../../figures/out/fig1_funnel.png)

### 5.1.2 Experiment 1: raw-yield regression misleads

On the {{metrics:experiment1.rows:int}} hold-out records:

| Model of raw yield | R² | MAE (t/ha) |
| --- | --- | --- |
| Mean yield of each series (no weather, no learning) | {{metrics:experiment1.series_mean.r2:f3}} | {{metrics:experiment1.series_mean.mae:f3}} |
| Identity codes only (crop, season, state) | {{metrics:experiment1.identity_only.r2:f3}} | {{metrics:experiment1.identity_only.mae:f3}} |
| Identity codes + weather | {{metrics:experiment1.identity_weather.r2:f3}} | {{metrics:experiment1.identity_weather.mae:f3}} |

All three reach a similarly high R², including the series mean, which knows nothing about weather. The high score
reflects *which* district and crop a record is, not the season's weather. This is why we evaluate weather
against each series' own trend (Section 4.4).

### 5.1.3 Model selection

Cross-validation on training years only chose **{{metrics:selection.model}}** with feature set
`{{metrics:selection.feature_set}}` and shrink k = {{metrics:selection.shrink}}. The trend-only baseline
had a cross-validated MAE of {{metrics:selection.cv_mae_baseline:f4}} (log units), and the best candidates
improved on it only slightly. Shrinking predictions by half lowered the error for the tree models. This
pattern matches a weak signal: the model's full-size predictions include noise.

### 5.1.4 Hold-out results

| Measure (hold-out years after {{metrics:years.train_end}}) | Value |
| --- | --- |
| Records | {{metrics:test.rows:int}} |
| Anomaly MAE, trend only | {{metrics:test.mae_base:f4}} |
| Anomaly MAE, weather model | {{metrics:test.mae_model:f4}} |
| **Skill** (95% district-cluster interval) | **{{metrics:test.skill:pct2}}** ({{metrics:test.skill_ci_district:ci_pct2}}) |
| Yield MAE, trend only (t/ha) | {{metrics:test.yield_mae_trend:f3}} |
| Yield MAE, weather model (t/ha) | {{metrics:test.yield_mae_model:f3}} |
| Reduction in yield MAE | {{metrics:test.yield_gain:pct2}} |
| Anomaly R² | {{metrics:test.r2_anomaly:f4}} |

The weather model's error is lower than the trend's, and the whole interval lies above zero. This
suggests that the season's weather carries a real but small signal beyond each district's trend. The
improvement is modest. An anomaly R² near zero means the model explains almost none of the year-to-year
*variance*: it improves the typical (absolute) error slightly but does not capture the large, rare
deviations. Most year-to-year scatter in district yields comes from factors the data do not contain,
such as pests, irrigation, management and reporting noise.

### 5.1.5 Results by crop and season

![Figure 2. Hold-out skill by crop with 95% confidence intervals. Dark bars: interval above zero.](../../figures/out/fig2_per_crop.png)

Skill varies widely between crops (Figure 2). Among the major crops:

| Crop | Records | Skill | 95% interval |
| --- | --- | --- | --- |
| Rice | {{metrics:per_crop[crop=Rice].n:int}} | {{metrics:per_crop[crop=Rice].skill:pct2_signed}} | {{metrics:per_crop[crop=Rice].ci:ci_pct2}} |
| Maize | {{metrics:per_crop[crop=Maize].n:int}} | {{metrics:per_crop[crop=Maize].skill:pct2_signed}} | {{metrics:per_crop[crop=Maize].ci:ci_pct2}} |
| Groundnut | {{metrics:per_crop[crop=Groundnut].n:int}} | {{metrics:per_crop[crop=Groundnut].skill:pct2_signed}} | {{metrics:per_crop[crop=Groundnut].ci:ci_pct2}} |
| Wheat | {{metrics:per_crop[crop=Wheat].n:int}} | {{metrics:per_crop[crop=Wheat].skill:pct2_signed}} | {{metrics:per_crop[crop=Wheat].ci:ci_pct2}} |

Rice, maize and groundnut are largely monsoon-dependent Kharif crops, and their intervals lie above zero. Wheat is
largely irrigated, and its interval includes zero: irrigation buffers rainfall shocks, which leaves less
for a weather model to explain.

| Season | Records | Skill | 95% interval |
| --- | --- | --- | --- |
| Kharif | {{metrics:per_season[season=Kharif].n:int}} | {{metrics:per_season[season=Kharif].skill:pct2_signed}} | {{metrics:per_season[season=Kharif].ci:ci_pct2}} |
| Rabi | {{metrics:per_season[season=Rabi].n:int}} | {{metrics:per_season[season=Rabi].skill:pct2_signed}} | {{metrics:per_season[season=Rabi].ci:ci_pct2}} |
| Whole Year | {{metrics:per_season[season=Whole Year].n:int}} | {{metrics:per_season[season=Whole Year].skill:pct2_signed}} | {{metrics:per_season[season=Whole Year].ci:ci_pct2}} |
| Summer | {{metrics:per_season[season=Summer].n:int}} | {{metrics:per_season[season=Summer].skill:pct2_signed}} | {{metrics:per_season[season=Summer].ci:ci_pct2}} |
| Winter | {{metrics:per_season[season=Winter].n:int}} | {{metrics:per_season[season=Winter].skill:pct2_signed}} | {{metrics:per_season[season=Winter].ci:ci_pct2}} |
| Autumn | {{metrics:per_season[season=Autumn].n:int}} | {{metrics:per_season[season=Autumn].skill:pct2_signed}} | {{metrics:per_season[season=Autumn].ci:ci_pct2}} |

Kharif, the largest season, has an interval above zero, while the Rabi interval includes zero. Summer is
the one season whose whole interval lies below zero: for Summer crops the weather model is slightly
*worse* than the trend, so Summer estimates should be treated with caution. Winter and Whole Year show
the highest skill, and both intervals lie above zero; they rest on fewer records, so their intervals are
wider and their exact values less certain than Kharif's.

### 5.1.6 Ablation

![Figure 3. Hold-out skill of the chosen model retrained on identity codes only, weather only, or both.](../../figures/out/fig3_ablation.png)

With identity codes alone, skill is {{metrics:ablation[set=identity_only].skill:pct2_signed}}
({{metrics:ablation[set=identity_only].ci:ci_pct2}}): knowing the crop, season and state gives no
improvement over the trend. Weather alone gives {{metrics:ablation[set=weather_only].skill:pct2_signed}}
({{metrics:ablation[set=weather_only].ci:ci_pct2}}), and weather with identity codes gives
{{metrics:ablation[set=identity_weather].skill:pct2_signed}} ({{metrics:ablation[set=identity_weather].ci:ci_pct2}}).
The skill therefore comes from the weather features.

### 5.1.7 Robustness

- **Leave-one-year-out (2002–2020):** skill {{metrics:loyo.skill:pct2}} ({{metrics:loyo.ci:ci_pct2}},
  bootstrap over years). Skill is above zero in every year except 2019, where it is
  slightly negative ({{metrics:loyo.per_year[year=2019].skill:pct2_signed}}). The single hold-out window
  is therefore not a lucky choice.
- **Spatial scale:** on the state-level panel ({{metrics:spatial.state.rows_test:int}} test records), skill
  is {{metrics:spatial.state.skill:pct2}} ({{metrics:spatial.state.ci:ci_pct2}}). District models trained
  on subsamples of the same size average {{metrics:spatial.district_subsampled.skill_mean:pct2}} (range
  {{metrics:spatial.district_subsampled.skill_min:pct2}} to {{metrics:spatial.district_subsampled.skill_max:pct2}}
  over {{metrics:spatial.district_subsampled.repeats}} repeats). Averaging over a state removes local
  reporting noise, so the weather signal is somewhat clearer at the larger scale. The district panel still
  has the advantage of locating exposure.

### 5.1.8 Which weather matters

Grouped permutation importance (increase in anomaly MAE when a group is scrambled; log units):

| Feature group | MAE increase |
| --- | --- |
| Timing (monthly rain and heat departures) | {{metrics:importance.timing:f4}} |
| Atmosphere (humidity, wind, radiation, evapotranspiration) | {{metrics:importance.atmosphere:f4}} |
| Water (rain, dry spells, water balance) | {{metrics:importance.water:f4}} |
| Heat | {{metrics:importance.heat:f4}} |
| Cold | {{metrics:importance.cold:f4}} |
| Soil wetness | {{metrics:importance.soil:f4}} |
| Thermal time | {{metrics:importance.thermal_time:f4}} |

All effects are small, consistent with the modest skill. The timing group ranks first. *When* in the
season rain or heat occurs therefore adds information beyond seasonal totals. This ranking is computed
on the test years, so it did not drive the choice of features: the monthly IMD features in model 3.0.0
were selected by time-ordered cross-validation on the training years (Section 5.1.3). The ranking is
consistent with that choice.

### 5.1.9 Summary

The two-stage model suggests a real but small weather signal in Indian district yields. The skill
interval lies above zero on the hold-out years, in leave-one-year-out evaluation and at state scale. The
signal is positive for the main monsoon crops (rice, maize, groundnut) but absent for largely irrigated
wheat and negative for Summer crops. The model improves the typical error but explains little
year-to-year variance, so its estimates describe average weather sensitivity, not single-season
forecasts.
