## 5.2 Climate impact results

### Weather scenarios

We compare five changes to daily weather observed during the 2011–2020 crop years. The scenarios add 1 °C or 2 °C to daily minimum, mean and maximum temperatures, change daily precipitation by −20% or +20%, or combine +2 °C with −20% precipitation. The scenarios apply these shifts to NASA POWER and to the IMD daily observations used by the selected model. For each district, crop, season and year, the trained model predicts a log yield anomaly from the observed weather and again from the perturbed weather. Both runs recompute the model's seasonal and monthly inputs using the same training-period weather normals. The yield impact in percent is `100 × [exp(a_scenario − a_observed) − 1]`. The same underlying yield trend applies to both predictions and cancels in the comparison.

Regional warming motivates the temperature sensitivity tests. The magnitudes are uniform changes to historical weather, chosen for comparison. The resulting yield changes describe how the fitted model responds to those perturbations. [IPCC AR6 regional fact sheet for Asia](https://www.ipcc.ch/report/ar6/wg1/downloads/factsheets/IPCC_AR6_WGI_Regional_Fact_Sheet_Asia.pdf)

| Scenario | Median impact across reliable district–crop–season groups (%) | Mean share outside the training range |
| --- | --- | --- |
| +1 °C | {{insights:scenarios[name=T+1].median_impact_pct:pct_value_signed}} | {{insights:scenarios[name=T+1].share_out_of_range:pct}} |
| +2 °C | {{insights:scenarios[name=T+2].median_impact_pct:pct_value_signed}} | {{insights:scenarios[name=T+2].share_out_of_range:pct}} |
| −20% rainfall | {{insights:scenarios[name=P-20].median_impact_pct:pct_value_signed}} | {{insights:scenarios[name=P-20].share_out_of_range:pct}} |
| +20% rainfall | {{insights:scenarios[name=P+20].median_impact_pct:pct_value_signed}} | {{insights:scenarios[name=P+20].share_out_of_range:pct}} |
| +2 °C and −20% rainfall | {{insights:scenarios[name=T+2,P-20].median_impact_pct:pct_value_signed}} | {{insights:scenarios[name=T+2,P-20].share_out_of_range:pct}} |

A crop enters the headline scenario summaries when the lower bound of its hold-out skill confidence interval exceeds zero. The training-range share counts seasons where at least one observed model input lies outside its training bounds. The model fills missing inputs with training medians. The range check uses observed inputs, so an unavailable month in a short season does not count as extrapolation. The out-of-range share accompanies each +2 °C result because the model has less support for those seasons.

The warming scenarios have larger median losses than either rainfall-only change in these simulations. The combined scenario has the largest median decline, and its out-of-range share shows that the estimated magnitude relies partly on extrapolation.

![Figure 4. Scenario yield impacts and the share outside the training range.](../../figures/out/fig4_scenarios.png)

### District vulnerability

Rank districts under +2 °C and −20% rainfall by the estimated mean yield change weighted by planted area. Each rank uses the reliable crop–season groups represented in that district. The table gives the ten districts with the lowest estimated changes. The map shows the same ranking inputs for all mapped districts. The underlying ranking also records each district's area-weighted out-of-range share. A comparison across districts should take account of differences in the crops represented and the amount of extrapolation.

| Rank | District | State | Impact | Main crop |
| --- | --- | --- | --- | --- |
| 1 | {{insights:top_vulnerable.0.district}} | {{insights:top_vulnerable.0.state}} | {{insights:top_vulnerable.0.impact_pct:pct_value_signed}} | {{insights:top_vulnerable.0.main_crop}} |
| 2 | {{insights:top_vulnerable.1.district}} | {{insights:top_vulnerable.1.state}} | {{insights:top_vulnerable.1.impact_pct:pct_value_signed}} | {{insights:top_vulnerable.1.main_crop}} |
| 3 | {{insights:top_vulnerable.2.district}} | {{insights:top_vulnerable.2.state}} | {{insights:top_vulnerable.2.impact_pct:pct_value_signed}} | {{insights:top_vulnerable.2.main_crop}} |
| 4 | {{insights:top_vulnerable.3.district}} | {{insights:top_vulnerable.3.state}} | {{insights:top_vulnerable.3.impact_pct:pct_value_signed}} | {{insights:top_vulnerable.3.main_crop}} |
| 5 | {{insights:top_vulnerable.4.district}} | {{insights:top_vulnerable.4.state}} | {{insights:top_vulnerable.4.impact_pct:pct_value_signed}} | {{insights:top_vulnerable.4.main_crop}} |
| 6 | {{insights:top_vulnerable.5.district}} | {{insights:top_vulnerable.5.state}} | {{insights:top_vulnerable.5.impact_pct:pct_value_signed}} | {{insights:top_vulnerable.5.main_crop}} |
| 7 | {{insights:top_vulnerable.6.district}} | {{insights:top_vulnerable.6.state}} | {{insights:top_vulnerable.6.impact_pct:pct_value_signed}} | {{insights:top_vulnerable.6.main_crop}} |
| 8 | {{insights:top_vulnerable.7.district}} | {{insights:top_vulnerable.7.state}} | {{insights:top_vulnerable.7.impact_pct:pct_value_signed}} | {{insights:top_vulnerable.7.main_crop}} |
| 9 | {{insights:top_vulnerable.8.district}} | {{insights:top_vulnerable.8.state}} | {{insights:top_vulnerable.8.impact_pct:pct_value_signed}} | {{insights:top_vulnerable.8.main_crop}} |
| 10 | {{insights:top_vulnerable.9.district}} | {{insights:top_vulnerable.9.state}} | {{insights:top_vulnerable.9.impact_pct:pct_value_signed}} | {{insights:top_vulnerable.9.main_crop}} |

The first three districts in the ranking are in Tamil Nadu, and rice is the main eligible crop in each.

![Figure 5. District sensitivity to +2 °C and 20% less rainfall.](../../figures/out/fig5_map.png)

### Crop response curves

The response curves use only crops with positive hold-out skill at the lower confidence bound. Figure 6 shows selected heat and rainfall features from the fitted model. For each crop and feature, the curve averages predictions as that feature varies over its 5th to 95th percentile range, with the other model inputs held at their sampled values. The resulting percentage effects are centered on the mean predicted log anomaly across the grid. If the model uses weather features alone, crop curves reflect the common fitted function evaluated over each crop's weather range and sampled conditions.

Research on wheat in northern India linked exposure above 34 °C to faster senescence. Controlled experiments in rice found that heat during flowering reduced spikelet fertility in the cultivars studied. Those studies measure temperature exposure at specific growth stages. The seasonal response curves describe the fitted relationship at district scale. Their temperature axis differs from the short, growth-stage-specific exposures studied in the literature. [Wheat senescence study](https://www.nature.com/articles/nclimate1356) · [Rice spikelet fertility study](https://academic.oup.com/jxb/article/58/7/1627/512931)

Over the sampled range, the rice curve generally falls as mean daily maximum temperature rises. The maize curve also falls across much of its seasonal rainfall grid, and the groundnut curve falls initially as the longest dry spell increases. Each curve varies one feature while holding the other model inputs fixed. This can create combinations of rainfall and temperature inputs that rarely occur together. Interpret the coordinated weather shifts in Figure 4 alongside these curves.

![Figure 6. Partial dependence on selected seasonal weather features.](../../figures/out/fig6_curves.png)

### Drought-year skill

Compare Kharif leave-one-year-out predictions in the four designated monsoon drought years with the remaining evaluation years. The drought grouping uses national monsoon conditions. Individual districts can therefore have different local rainfall conditions within each group. Bootstrap confidence intervals by crop year and interpret the drought interval in light of the four available drought-year clusters. The shortfall hit rate is the fraction of observed Kharif losses of at least 20% below trend for which the model predicted a negative yield anomaly. [IMD monsoon records](https://imdpune.gov.in/cmpg/lrf/LRF_Veri_89-2021.html) · [RBI review of monsoon performance](https://www.rbi.org.in/Scripts/BS_ViewBulletin.aspx?Id=18289)

| Measure | Value | 95% confidence interval |
| --- | --- | --- |
| Skill in 2002, 2009, 2014 and 2015 | {{insights:drought.skill_drought:pct_signed}} | {{insights:drought.ci_drought:ci_pct}} |
| Skill in the other Kharif evaluation years | {{insights:drought.skill_normal:pct_signed}} | {{insights:drought.ci_normal:ci_pct}} |
| Share of observed shortfalls detected | {{insights:drought.shortfall_hit_rate:pct}} | Unavailable |

The estimated skill is positive for both groups. Their confidence intervals overlap, so the difference is descriptive. The detection calculation uses a rounded log-anomaly cutoff of −0.223; its denominator is all observed Kharif shortfalls across the evaluation years.
