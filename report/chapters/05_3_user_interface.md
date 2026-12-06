### 5.3.7 User interface

The React and TypeScript frontend presents the district-level yield estimates and climate analysis in seven views. It requests results from the FastAPI backend and uses the model status response to decide which results are available. The app labels demo data, reports API failures and shows the Climate Risk navigation entry when the backend confirms that the insights match the loaded model. Methodology uses live feature metadata when available and includes a clearly labelled reference for the published feature definitions.

| View | What the user can do |
| --- | --- |
| Overview | Read hold-out skill and its confidence interval, see dataset coverage, and inspect the districts with the largest estimated losses under the combined scenario. |
| Weather Simulator | Select a historical crop season, change temperature and rainfall, and compare the trend, model estimate and observed yield. |
| Climate Explorer | Compare a seasonal weather feature with its training-period normal and inspect observed and trend yields by crop year. |
| Crop Comparison | Compare observed, trend and estimated yields across crops for one district and season. Inspect hold-out skill with confidence intervals and plot an audited crop response curve. |
| ML Research Lab | Compare feature sets, view the direct-yield experiment and spatial evaluation, and inspect held-out-year skill and grouped feature importance. |
| Methodology | Follow the data and evaluation workflow and look up features, units, descriptions and training ranges. |
| Climate Risk | Inspect district sensitivity on the map, review vulnerability rankings and scenario medians, and read the Kharif drought-year evaluation. |

![Overview showing the published test skill, evaluation coverage and district vulnerability summary.](../screenshots/overview.png)

The simulator sends the selected district, crop, season, year and weather changes to the API. It shows an out-of-range warning and lists the affected features when the backend flags extrapolation. The observed-weather comparison and the precomputed district scenarios are displayed separately because they use different reference cases.

![Weather Simulator comparing yields for a historical rice season with an out-of-range warning.](../screenshots/simulator.png)

Climate Risk joins the backend’s district estimates to the simplified GADM geometry using state and district. The map uses a symmetric yield-impact scale centered on zero. Grey districts have no reliable estimate. A labelled district selector provides keyboard access to the same details available through the map. The map presents model sensitivity to warming and reduced rainfall.

![Climate Risk map with a selected district, a zero-centered impact scale and an explicit category for missing reliable estimates.](../screenshots/climate_risk.png)

The interface uses labelled selectors, visible focus, semantic tables, and explicit loading and error states. The frontend test suite checks status banners, district changes, simulator requests and warnings, pending insights, and feature metadata. Browser checks exercised all seven routes against the trained model and audited climate outputs, including the simulator’s zero-adjustment and out-of-range cases, keyboard access to district details, and a phone-width layout.
