# Role D viva walkthrough

## Slide 11 — Live app demonstration

**Slide copy**

- Overview displays hold-out weather skill and the confidence interval.
- Weather Simulator compares a historical crop season with a user-selected weather change.
- Climate Risk maps model-estimated yield sensitivity by district.

**Slide visual** · [Climate Risk screenshot](screenshots/climate_risk.png)

Use the [Overview](screenshots/overview.png) and [Simulator](screenshots/simulator.png) screenshots if the live app is unavailable. The demonstration follows the order below.

| Time | Screen | What to show |
| --- | --- | --- |
| 0:00–0:45 | Overview | Read the hold-out skill and confidence interval. Explain that skill measures improvement over the trend-only baseline. Point out the exposed-district summary. |
| 0:45–2:00 | Weather Simulator | Select Karnataka, Belagavi, Rice, Kharif, 2018. Run zero adjustment to establish the observed-weather comparison. Try +2 °C and −20% rainfall. Move to +3 °C and −50% rainfall to show the low-confidence warning and the list of features outside the training range. |
| 2:00–3:05 | Climate Risk | Select Tamil Nadu · Virudhunagar. Explain its estimated impact and the symmetric zero-centered colour scale. Grey districts have no reliable estimate. |
| 3:05–3:40 | ML Research Lab | Point to the ablation comparisons and confidence intervals. Explain that each bar is measured relative to the trend-only baseline. |
| 3:40–4:00 | Wrap-up | If results are unavailable, show the API status message and explain that numerical results are gated by model availability and insight readiness. |

Use the audited model and climate releases in rehearsal. Open the app and confirm that the Climate Risk tab is visible before presenting. The backup recording is `figures/out/role_d_viva.webm`.
