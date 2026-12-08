## 2. Literature survey

<!-- Writer: Role B (Tharun). Cited papers only; reference numbers point to references.md.
     Before submission: open every reference and confirm authors, year, volume and pages. -->

### 2.1 Statistical crop-weather models

Statistical models relate observed yields to observed weather across many places and years. Schlenker
and Roberts [2] showed with US county data that yields of maize, soybean and cotton rise slowly with
temperature up to a crop-specific threshold and fall steeply above it, which is why degree-days above a
high threshold (extreme degree days) are now a standard feature. Lobell and Burke [3] tested
statistical approaches against simulated yields and found that time-series and panel models, which use
variation within the same place over time, recover temperature responses far better than
cross-sectional models, which can confuse climate with other differences between places. Lobell, Schlenker and Costa-Roberts [4] used such models to estimate that
temperature trends since 1980 had already reduced global wheat and maize production.

For India, Auffhammer, Ramanathan and Vincent [6] linked rice harvests to temperature, rainfall and
aerosols; Lobell, Sibley and Ortiz-Monasterio [5] used satellite data to show that days above 34 °C
accelerate wheat senescence in north India; and Gupta, Somanathan and Dey [23] found that both warming
and air pollution have reduced Indian wheat yields. These studies motivate the heat, rainfall and
water-balance features used here, including FAO-56 reference evapotranspiration [1].

### 2.2 Machine learning for yield prediction

A systematic review of machine-learning yield prediction [12] found that random forests, gradient
boosting and neural networks are the most used learners, with temperature, rainfall and soil variables as
the most common inputs. Many of the reviewed studies predict the yield level directly and evaluate with
random train/test splits. This project uses ridge regression [20], random forests [19] and histogram
gradient boosting [24] from scikit-learn [13], chosen by cross-validation on training years only.

### 2.3 Limitations of existing work (the gap)

The project design responds to five recurring problems:

1. **Direct regression of yield levels.** Yield levels differ mainly between districts and over time
   because of technology. A model that predicts the level can reach a high R² by recognising the
   district and the year, without learning anything about weather [3]. We therefore model the deviation
   from each series' own trend and report skill against a trend-only baseline (Experiment 1 in
   Chapter 5.1 demonstrates the problem on our data).
2. **Random train/test splits.** Records from the same year share the same weather, and records from the
   same series share the same trend, so random splits leak information and overstate skill [11]. We use
   expanding-window cross-validation, a single time-ordered hold-out and leave-one-year-out evaluation.
3. **Calendar misalignment.** Indian crop statistics are reported by agricultural year. A Rabi crop of
   crop year 2015-16 is sown in November 2015 and harvested in early 2016; aligning it with the wrong
   winter silently removes the weather signal. Season windows are therefore defined per season, and the
   Rabi alignment is checked against the data (Chapter 4).
4. **Spatial aggregation.** State averages hide the variation between districts. We compare district- and
   state-level models of the same size (Chapter 5.1).
5. **Units and data quality.** Some crops are reported in bales or nuts rather than tonnes, and district
   boundaries change over time. Only tonne-reported crops are kept, and every district match is logged.

### 2.4 Weather data

NASA POWER provides daily agro-climatology at about 0.5° resolution for any point [15]. IMD gridded
products provide daily rainfall at 0.25° [7] and maximum/minimum temperature at 1° [8] from Indian
station networks; we average both over district polygons (GADM 4.1 boundaries [17]). Trends are
estimated with the Theil-Sen estimator [9, 10], which is robust to outlying years, and uncertainty with a
cluster bootstrap [18]. Response curves use partial dependence [22].
