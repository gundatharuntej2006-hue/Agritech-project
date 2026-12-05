# Role C report contribution

Draft for the project report. The results tables, figure references and district-specific conclusions are pending the run on `artifacts-v1` and the Role C audit.

## 5.2 Climate impact results

### Weather scenarios

We compare five changes to daily weather observed during the 2011–2020 crop years. The scenarios add 1 °C or 2 °C to daily minimum, mean and maximum temperatures, change daily precipitation by −20% or +20%, or combine +2 °C with −20% precipitation. The scenarios apply these shifts to NASA POWER and to the IMD daily observations used by the selected model. For each district, crop, season and year, the trained model predicts a log yield anomaly from the observed weather and again from the perturbed weather. Both runs recompute the model's seasonal and monthly inputs using the same training-period weather normals. The yield impact in percent is `100 × [exp(a_scenario − a_observed) − 1]`. The same underlying yield trend applies to both predictions and cancels in the comparison.

Regional warming motivates the temperature sensitivity tests. The magnitudes are uniform changes to historical weather, chosen for comparison. The resulting yield changes describe how the fitted model responds to those perturbations. [IPCC AR6 regional fact sheet for Asia](https://www.ipcc.ch/report/ar6/wg1/downloads/factsheets/IPCC_AR6_WGI_Regional_Fact_Sheet_Asia.pdf)

| Scenario | Median impact across reliable district–crop–season groups (%) | Mean share outside the training range |
| --- | --- | --- |
| +1 °C | Pending | Pending |
| +2 °C | Pending | Pending |
| −20% rainfall | Pending | Pending |
| +20% rainfall | Pending | Pending |
| +2 °C and −20% rainfall | Pending | Pending |

Populate this table from `insights.json`. A crop enters the headline scenario summaries when the lower bound of its hold-out skill confidence interval exceeds zero. The training-range share counts seasons where at least one checked model input lies outside its training bounds. Report this share alongside each +2 °C result.

### District vulnerability

Rank districts under +2 °C and −20% rainfall by the estimated mean yield change weighted by planted area. Each rank uses the reliable crop–season groups represented in that district. Show the top ten districts from `insights.json` with their state, impact and main crop. Pair the table with the vulnerability map and refer to the area-weighted out-of-range share in `vulnerability.csv`. A comparison across districts should take account of differences in the crops represented and the amount of extrapolation.

### Crop response curves

Show two or three curves based on the weather features that are available in the selected model. For each crop and feature, the curve averages predictions as that feature varies over its 5th to 95th percentile range, with the other model inputs held at their sampled values. The resulting percentage effects are centered on the mean predicted log anomaly across the grid. If the model uses weather features alone, crop curves reflect the common fitted function evaluated over each crop's weather range and sampled conditions.

Research on wheat in northern India linked exposure above 34 °C to faster senescence. Controlled experiments in rice found that heat during flowering reduced spikelet fertility in the cultivars studied. Those studies measure temperature exposure at specific growth stages. Use them to interpret the direction and timing of heat effects and describe any bend in the seasonal response curves in terms of the actual model feature. [Wheat senescence study](https://www.nature.com/articles/nclimate1356) · [Rice spikelet fertility study](https://academic.oup.com/jxb/article/58/7/1627/512931)

### Drought-year skill

Compare Kharif leave-one-year-out predictions in the four designated monsoon drought years with the remaining evaluation years. The drought grouping uses national monsoon conditions. Individual districts can therefore have different local rainfall conditions within each group. Bootstrap confidence intervals by crop year and interpret the drought interval in light of the four available drought-year clusters. The shortfall hit rate is the fraction of observed Kharif losses of at least 20% below trend for which the model predicted a negative yield anomaly. [IMD monsoon records](https://imdpune.gov.in/cmpg/lrf/LRF_Veri_89-2021.html) · [RBI review of monsoon performance](https://www.rbi.org.in/Scripts/BS_ViewBulletin.aspx?Id=18289)

| Measure | Value | 95% confidence interval |
| --- | --- | --- |
| Skill in 2002, 2009, 2014 and 2015 | Pending | Pending |
| Skill in the other Kharif evaluation years | Pending | Pending |
| Share of observed shortfalls detected | Pending | Unavailable in the current summary |

Populate the table from `insights.json`. Review the number of shortfall rows in `drought.json` before interpreting the hit rate.

## 6. Outcomes and remaining work

The district ranking can identify where further assessment of drought-tolerant varieties, irrigation access or crop insurance would be most valuable. Prioritization should consider the size of the estimated losses, how many crops contributed to the rank, and how often the scenario moved model inputs outside the training range. District-specific conclusions depend on the audited results and Kunal's final figures.

The analysis relies on district-level yields, seasonal weather summaries and uniform weather shifts. Differences in irrigation, management, planting dates and crop varieties can affect yield responses within a district. Seasonal aggregates can also obscure a brief heat event during a sensitive growth stage. Review the project's Rabi boundary check before drawing conclusions about winter crops. Future work can incorporate irrigation data, use satellite observations to improve estimates of crop timing, and apply regionally varying CMIP6 projections to test more realistic combinations of heat and rainfall.

## Climate slides and viva notes

1. **Scenario chart.** Explain the observed-weather comparison and read the out-of-range share with the +2 °C result.
2. **District map and top-ten table.** Explain the area weights and crop eligibility rule. Discuss specific districts only after the audit.
3. **Response curves.** Explain the horizontal axis and the model baseline. Relate wheat or rice findings to the growth stage studied in the literature.
4. **Drought and adaptation.** Show the Kharif skill estimates alongside their intervals and explain what the shortfall hit rate measures. End with one adaptation implication supported by the results and one limitation.
