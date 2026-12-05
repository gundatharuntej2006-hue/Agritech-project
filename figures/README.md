# Chapter 5.2 figures

Run from the repository root after Roles A and C produce the artefacts.

```powershell
python -m pip install -r figures/requirements.txt
python figures/make_map_data.py
python figures/make_figures.py
```

The map builder joins GADM 4.1 level-2 district boundaries at `data/raw/gadm41_IND_2.shp` to Role A’s `data/interim/district_map.parquet`. It writes `artifacts/insights/districts.geojson` and attaches Role C’s rank and impact when `vulnerability.csv` is available. Both scripts accept `--artifacts` for a different artefact directory. Run either with `--help` to see the full set of options.

The report script requires `metrics.json` and `insights/insights.json` to identify themselves as non-demo. It also reads `insights/districts.geojson`, `insights/vulnerability.csv`, and `insights/response_curves.json`. It writes the three 150 dpi PNGs below to `figures/out/`. The scenario chart reads Role C’s published medians and out-of-range shares directly. The district map joins the current ranking to the available geometry, so it can also use a boundaries-only GeoJSON.

| File | Caption |
| --- | --- |
| `fig4_scenarios.png` | Median model-estimated yield change for each scenario across reliable district–crop–season groups. The right-hand column shows the mean share of seasons outside the training range within those groups. |
| `fig5_map.png` | Area-weighted model sensitivity to +2 °C and 20% less rainfall by matched district. Grey districts have no reliable estimate. |
| `fig6_curves.png` | Crop-specific partial dependence on the selected seasonal weather features. The effect is centered on the mean predicted log anomaly across the published grid. |

By default the response figure prefers maximum-temperature curves for wheat and rice and a rainfall curve for maize, where available. It fills any remaining slots from the published pairs without using effect size to select them. Specify two or three pairs to match the crops or features discussed in the chapter.

```powershell
python figures/make_figures.py --curve Wheat:t_max --curve Rice:t_max
```

Use the PNGs for the report and slides once the project artefacts have been audited.
