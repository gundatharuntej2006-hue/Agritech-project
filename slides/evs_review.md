<!-- EVS Review 2 deck in the official BAIP508 format (slides/evs-review2-template.pptx, 12 slides).
     Writer: Role B (Tharun) from the report chapters; each owner checks their slide.
     Build: py scripts/make_evs_deck.py  ->  slides/build/EVS_Review2.pptx
     Numbers are placeholders filled by scripts/build_report.py from the audited artefacts - never type a
     result here. Citations [@N] use the report's reference numbers (report/chapters/references.md); the
     deck script renumbers them in order of first citation and writes the IEEE list on the last slide.
     Section syntax: "# <slide no> <title>", then optional "sub:", "- " bullets ("  - " level 2),
     "| table |" rows, "flow:" boxes ("Title :: detail", joined by " -> "), "![caption](path)" pictures
     and "Notes:" speaker notes. Slide 2 (Content) keeps the template's list. -->

# 1 Title
title: ML-Based Weather Impact Analysis for Agriculture
member: Atul Dhull | USN: ____________
member: Tharun Tej | USN: ____________
member: Ritika Girish Kulkarni | USN: ____________
member: Kunal | USN: ____________
guide: Prof. Niranjanamurthy M.
guide_dept: Department of AI & ML, BMSIT&M

# 3 Introduction
- **Domain:** climate impact on agriculture. Most of India's cropped area depends on the monsoon, so a hotter season or a late or weak monsoon changes what a district harvests.
- **Environmental issue:** rising temperatures have already lowered wheat and rice yields in India [@4, @5, @6, @23], and further warming is projected over South Asia this century [@14].
- **Causes and consequences:** heat stress during flowering and grain filling, rainfall deficits and long dry spells reduce yields, which threatens farm incomes and food security.
- **The difficulty:** district yield records mix two signals. Most change over two decades is technology (varieties, irrigation, fertiliser); only the deviation from that trend carries the weather signal.
- **Purpose:** measure honestly how much the weather of a season changes district yields, show which crops and districts are most exposed, and put the results in a tested web application.
Notes: Tharun. Set up why a trend baseline is needed before any model is discussed.

# 4 Literature Survey
| Existing approach | Limitation / research gap | How this project addresses it |
| Regressing raw yield levels on weather [@3] | High R² comes from knowing the district and crop, not from the weather | Predict each series' deviation from its own trend; report skill against a trend-only baseline |
| Random train/test splits in ML yield studies [@11, @12] | The same years and series appear in training and test data, so skill is overstated | Time-ordered cross-validation up to {{metrics:years.train_end}}, one untouched hold-out, leave-one-year-out |
| Calendar-year weather windows | Rabi crops are sown in one year and harvested in the next, so the wrong weather is used | Season-specific windows (Kharif, Rabi, Summer, Winter, Autumn, Whole Year) |
| State or national averages [@2, @4] | Aggregation hides how districts differ | District panel with NASA POWER and IMD gridded weather [@7, @8]; a state panel only for comparison |
| Point estimates without uncertainty | A small skill may be noise | 95% cluster-bootstrap intervals [@18] and an independent audit of every reported number |
Notes: Tharun. One row per gap; the right-hand column is our design answer.

# 5 Literature Survey
- High temperatures reduce crop yields non-linearly; heat above crop-specific thresholds is the most damaging [@2, @5].
- In India, warming and air pollution have already reduced rice and wheat yields [@6, @23].
- Random forests and gradient boosting are among the most used yield-prediction models [@12], but random splits overstate their skill on future years [@11].
- **Research gap:** few studies measure, at district level across India, how much a season's weather adds beyond each district's own trend, with time-ordered evaluation and confidence intervals.
- **How the gap guides this project:** a trend baseline plus a weather-anomaly model, evaluation only on unseen years, intervals on every skill, and climate scenarios restricted to crops whose skill is reliably above zero.
Notes: Tharun.

# 6 Problem Statement and Objectives
- **Problem statement:** given the weather a cropping season actually experienced, how much better can a district's crop yield be estimated than by extrapolating that district's own trend, and which crops and districts are most exposed to a warmer, drier climate?
- **Objectives**
  - Build a leak-free district panel: {{metrics:data.series_ge_min_years:int}} district-crop-season-year records, {{metrics:data.districts:int}} districts, {{metrics:data.crops:int}} crops, {{metrics:years.start}}–{{metrics:years.end}}.
  - Separate the technology trend from the weather with a two-stage model.
  - Measure the value of weather honestly: skill against a trend-only baseline on unseen years, with 95% confidence intervals.
  - Estimate climate exposure: warming and rainfall scenarios, a district vulnerability ranking, crop response curves and a drought-year check.
  - Make the results usable and verifiable: a web application and an independent audit of every reported number.
Notes: Tharun.

# 7 Proposed Methodology
sub: Workflow of the proposed system
flow: Data collection :: DES crop statistics [@16], NASA POWER [@15], IMD grids [@7, @8] -> Cleaning and panel :: quality filters, GADM district matching [@17], season windows -> Weather features :: seasonal heat, rain, dry spells, monthly timing; departures from normals -> Stage 1: trend :: 0.3 × Theil–Sen line [@9] + 0.7 × mean of the last 3 years -> Stage 2: ML model :: random forest [@19] predicts ln(yield / trend); chosen by CV on ≤ {{metrics:years.train_end}} -> Evaluation :: hold-out and leave-one-year-out skill, bootstrap CIs [@18] -> Climate insights :: scenarios, vulnerability ranking, response curves, drought years -> Web app and audit :: FastAPI + React app; the audit recomputes every number
- **Data collection:** secondary data only - government crop statistics and satellite-derived and gridded weather; no field survey.
- **Tools:** Python (pandas, scikit-learn), FastAPI, React + TypeScript, Docker, pytest and Vitest, GitHub.
- **Proposed solution:** a decision-support tool that shows where weather drives yield losses, to guide adaptation planning.
Notes: Atul presents stages 1-6, Ritika stage 7, Kunal and Tharun stage 8.

# 8 Implementation
- **Data and ML pipeline (Atul):** scripted steps (pipeline/01-08) from raw files to the trained model and metrics.json; every filter step is logged.
- **Climate insights (Ritika):** scenarios, vulnerability ranking, response curves and the drought-year check, tied to the loaded model version.
- **Backend, audit and report (Tharun):** FastAPI serves the 18 contract endpoints; the simulator reuses the training feature code; the audit passes {{audit:passed}} of {{audit:total}} checks.
- **Frontend and figures (Kunal):** React + TypeScript app with seven views, including the Weather Simulator and the Climate Risk map; Docker Compose deployment.
![Overview](report/screenshots/overview.png)
![Weather Simulator](report/screenshots/simulator.png)
![Climate Risk map](report/screenshots/climate_risk.png)
Notes: Kunal can switch to the live app here.

# 9 Results and Impact
- **Weather adds a real but small signal:** hold-out skill {{metrics:test.skill:pct2}} (95% CI {{metrics:test.skill_ci_district:ci_pct2}}); leave-one-year-out {{metrics:loyo.skill:pct2}} ({{metrics:loyo.ci:ci_pct2}}); state panel {{metrics:spatial.state.skill:pct2}}.
- **Reliable crops:** rice, maize and groundnut; wheat and Summer-season crops are not.
- **Climate exposure:** +2 °C with 20% less rain gives a median yield change of {{insights:scenarios[name=T+2,P-20].median_impact_pct:pct_value2_signed}}; {{insights:scenarios[name=T+2,P-20].share_out_of_range:pct}} of seasons lie outside the training range.
- **Most exposed districts:** {{insights:top_vulnerable.0.district}} ({{insights:top_vulnerable.0.state}}), {{insights:top_vulnerable.1.district}} ({{insights:top_vulnerable.1.state}}), {{insights:top_vulnerable.2.district}} ({{insights:top_vulnerable.2.state}}).
- **Impact:** shows planners and farmers where drought-tolerant varieties, irrigation access or crop insurance would matter most.
- **Evidence:** every number above is recomputed from the raw predictions by the audit.
![District sensitivity to +2 °C and 20% less rainfall](figures/out/fig5_map.png)
Notes: Atul the first two bullets, Ritika the rest.

# 10 Conclusion
- Built a reproducible, audited district panel and a two-stage model covering {{metrics:data.crops:int}} crops in {{metrics:data.districts:int}} districts.
- All five objectives were met: trend separated from weather, the value of weather measured with intervals, climate exposure estimated, and the results served in a tested and audited web application.
- The weather lowers the typical error but explains little year-to-year variance (anomaly R² {{metrics:test.r2_anomaly:f4}}); warming, more than a rainfall change, drives the estimated losses.
- **Limitations:** one weather point per district (NASA POWER), no irrigation data, a single hold-out window.
- **Future work:** irrigation share, sowing dates from satellite observations, CMIP6 climate projections and more recent years.
Notes: All.

# 11 SDG Mapping
| SDG | Target | Direct connection |
| SDG 2 - Zero Hunger | 2.4 Sustainable food production and resilient agriculture | Identifies the crop-district combinations most sensitive to heat and drought, to support crop choice, sowing dates and irrigation planning that keep production resilient |
| SDG 13 - Climate Action | 13.1 Resilience and adaptive capacity to climate hazards | The district vulnerability ranking and the drought-year analysis show where adaptation effort would protect the most production |
| SDG 13 - Climate Action | 13.3 Awareness and capacity on climate change | The web application lets a user change a past season's temperature and rainfall and see the model's estimate, with a warning when the change goes beyond the training data |
- Targets from the UN 2030 Agenda [@21].
Notes: Tharun.
