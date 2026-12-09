# Viva preparation - Role A (Atul)

Short answers to rehearse aloud. Each points to the code that proves it - be ready to open the file.
Numbers are from `artifacts/metrics.json` (model 3.0.0, artifacts-v1.2).

## The headline in one breath

Weather lowers the typical error of a district's yield estimate by **0.56%** (95% interval 0.33% to
0.77%) compared with the district's own trend, on 36,698 hold-out records from 2016-2020. Across all
years left out one at a time it is **1.68%** (1.17% to 2.23%). Small, but the interval is above zero:
the weather signal is real and modest.

## Questions the guide assigns to Role A

**Why not just predict yield? Your R² would be 0.9.**
Because the high R² comes from knowing *which* series it is, not the weather. On the hold-out years,
each series' own average already gives R² 0.911. Crop, season and state codes alone give 0.901, and
adding weather gives 0.908 (Experiment 1). So we predict the deviation from each series' trend - the
part technology does not explain - and measure weather on that (`pipeline/07_evaluate.py`).

**What exactly is the target and the baseline?**
- Stage A: a trend per district-crop-season series, built only from earlier years. It is 0.3 x a Theil-Sen
  line + 0.7 x the mean of the last 3 known years, with the weights chosen on 2007-2015 only
  (`core/trend.py`, `rolling_trend`).
- The anomaly is `a = log(yield / trend)` (`core/model.py`, `add_trend`).
- Baseline: predict a = 0 ("this season lands on its trend"). Skill = 1 - sum|a - a_hat| / sum|a|
  (`core/model.py`, `skill`).

**How did you choose the model without peeking at the test years?**
Time-ordered cross-validation on training years only: three expanding folds (train to 2006 / test
2007-09, to 2009 / 2010-12, to 2012 / 2013-15) - `core/model.py`, `FOLDS`, `cv_table`. The grid was
learners (ridge, random forest, gradient boosting) x five feature sets x prediction scale k (0.25, 0.5,
0.75, 1.0). Fill values and winsor limits are computed inside each fold. The winner: random forest,
feature set `id+v2+imd+monthly`, k = 0.5 (CV MAE 0.2316 vs baseline 0.2345). It was refitted on
1997-2015 and tested once.

**Why multiply the predictions by 0.5?**
The signal is weak, so a forest's full-size predictions overshoot as often as they help. Scaling them
down lowers absolute error. k was chosen by CV, not on the test years (`core/model.py`, `Shrunk`).

**How do you know the 0.56% is not luck?**
The 95% interval is a cluster bootstrap over **districts** (1000 draws), so records from the same
district are resampled together (`core/model.py`, `boot_skill`). The interval 0.33%-0.77% excludes
zero. Leave-one-year-out gives 1.68% and is positive in 18 of the 19 years; only 2019 is negative
(-0.33%).

**The anomaly R² is -0.0004. Doesn't that mean the model is useless?**
No - they measure different things. Skill is a reduction in *typical (absolute)* error. R² is about
*squared* error, which is dominated by a few huge shocks (floods, crop failures) that seasonal weather
averages cannot predict. The model trims many small errors slightly but does not catch the rare big
ones. Never say "explains X% of the variance".

## Likely follow-ups

**Does the skill really come from weather, or from the crop/state codes?** (ablation)
Codes only: -0.10%. Weather only: 0.56%. Both: 0.56%. The codes add nothing by themselves - the skill
is weather (`pipeline/07_evaluate.py`, ablation uses the chosen model's features).

**Which weather matters most?** (grouped importance)
Scrambling each group together on the test years: timing (when rain and heat happen in the season) >
atmosphere > water > heat > cold > soil > thermal time (slightly negative). All effects are small, in
line with the skill (`core/model.py`, `grouped_importance`). This ranking uses the test years, so it did
**not** drive the choice of features - CV did. It only agrees with it.

**Where does it work and where not?**
- Works: rice 0.68%, maize 0.55%, groundnut 0.89% (all intervals above zero); Kharif 0.52%.
- Does not: wheat -0.40% (interval includes zero; mostly irrigated, so weather matters less).
- Summer crops: -0.89% (-1.38% to -0.46%), the whole interval below zero. The model is slightly
  worse than the trend there - say so plainly.
- Winter and Whole Year are highest (2.47%, 1.74%), both intervals above zero, but on fewer records.

**Why is the state-level panel higher (1.36%)?**
Averaging districts into states removes local reporting noise, so the weather signal is clearer. It is
**not** a test on unseen states. To be fair we compare it with district panels subsampled to the same
size: they average 0.48% (0.14% to 0.75%, 10 repeats). So the gain comes from averaging, not from
having fewer rows.

**Where does the data come from and what did you throw away?**
DES district crop statistics 1997-2020 (455,359 raw records). We keep crops measured in tonnes, drop
tiny areas and extreme yields, match districts to weather (fuzzy match, threshold 0.84, every match
checked by hand - `pipeline/02_geo_match.py`) and keep series with at least 10 years. Result: 174,647
district-crop-season-year records, 9,372 series, 628 districts, 47 crops, 32 states/UTs. Every step is
logged in `artifacts/filter_log.json` (figure 1).

**What weather features, and from where?**
NASA POWER daily data at one point per district (25 features: heat, water, cold, soil, atmosphere,
thermal time, FAO-56 water balance - `core/features.py`), IMD gridded rain and temperature averaged over
the district polygon (11 features - `core/imd.py`), and 10 monthly timing features (rain and heat
departures in the first five months of the season). Plus crop, season and state codes: 49 inputs.

**How did you match the Rabi season to the right weather year?**
We tested it on 7,533 training records. With November Y - March Y+1 the yield anomaly correlates
negatively with temperature (-0.115), as expected for a winter crop. Shifted one year earlier it turns
positive (+0.095). So the data support our window (`core/seasons.py`).

**Did you tune on the test set? You report v1, v2 and v3 on the same years.**
Each version was evaluated on 2016-2020 once, and every change was chosen on data up to 2015. All
three results are kept (`artifacts/v1`, `artifacts/v2`). The final model is the one CV preferred, not
the one with the best test score. Being honest: looking at the test years three times is a small risk,
which is why we also report leave-one-year-out.

**Is leave-one-year-out clean?**
Yes - for each left-out year the weather normals are refitted without that year, and the trend only uses
earlier years. Its interval is a bootstrap over years.

**Limitations to state yourself.**
One weather point (POWER) per district; no irrigation or sowing-date data; district statistics are
noisy; a single hold-out window; the Whole Year window (June Y - May Y+1) is an assumption.

## Demo to have ready

- `py -m pytest tests/core -q` - white-box tests of the trend, shrinkage, CV folds, IMD features.
- Open `artifacts/metrics.json` and show the skill, interval and `protocol` block.
- In the app, Simulator with 0 °C / 0% change gives exactly 0% change - the same features as training.
