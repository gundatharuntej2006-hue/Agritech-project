"""Render report figures from the published model and climate artefacts."""

import argparse
import json
from math import isfinite
from pathlib import Path
from tempfile import TemporaryDirectory

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
DISTRICT = ["state", "district"]
LOSS, GAIN, MISSING = "#a92e36", "#2166ac", "#d6d9dc"
INK, MUTED, GRID = "#22303a", "#485865", "#dce2e7"
FIGURE_NAMES = {
    "funnel": "fig1_funnel.png",
    "per_crop": "fig2_per_crop.png",
    "ablation": "fig3_ablation.png",
    "scenarios": "fig4_scenarios.png",
    "map": "fig5_map.png",
    "curves": "fig6_curves.png",
}
FUNNEL_STAGES = {
    "raw": "Raw crop observations",
    "in_scope": "Within the study scope",
    "tonne_crops": "Production measured in tonnes",
    "area_prod_present": "Area and production available",
    "area_ge_min": "Meets minimum planted area",
    "tails_trimmed": "After trimming yield extremes",
    "matched_weather": "District matched to weather",
    "joined_weather": "Seasonal weather joined",
    "series_ge_min_years": "Meets minimum series length",
}
ABLATION_LABELS = {
    "identity_only": "Identity only",
    "weather_only": "Weather only",
    "identity_weather": "Identity + weather",
}
FEATURE_LABELS = {
    "t_max": "Mean daily maximum temperature (°C)",
    "edd30": "Heat above 30 °C (°C-days)",
    "p_tot": "Seasonal rainfall (mm)",
    "d_max": "Longest dry spell (days)",
    "n_heat": "Days above 35 °C (days)",
    "wb": "Seasonal water balance (mm)",
}


def read_json(path):
    with path.open(encoding="utf-8") as source:
        return json.load(source)


def funnel_figure(log):
    stages = [(label, log[key]) for key, label in FUNNEL_STAGES.items() if key in log]
    if not stages:
        raise ValueError("filter_log.json contains no observation counts.")
    labels, values = zip(*stages, strict=True)
    fig, ax = plt.subplots(figsize=(8.1, 4.5), layout="constrained")
    fig.suptitle("Crop observations through the data pipeline", weight="bold")
    bars = ax.barh(labels, values, color=GAIN, height=0.58)
    ax.bar_label(bars, labels=[f"{value:,}" for value in values], padding=5, fontsize=9)
    ax.invert_yaxis()
    ax.margins(x=0.18)
    ax.set_xlabel("Observations remaining")
    ax.grid(axis="x", color=GRID)
    ax.set_axisbelow(True)
    return fig


def skill_figure(rows, label_key, title, *, tall=False):
    if not rows:
        raise ValueError(f"No rows are available for {title}.")
    fig, ax = plt.subplots(figsize=(8.1, max(3.1, 1.65 + len(rows) * 0.235)), layout="constrained")
    fig.suptitle(title, weight="bold")
    labels = []
    for y, row in enumerate(rows):
        key = row[label_key]
        labels.append(key if tall else ABLATION_LABELS.get(key, key))
        skill = row["skill"]
        low, high = row["ci"]
        if any(value is None for value in (skill, low, high)):
            ax.annotate("Unavailable", (0, y), textcoords="offset points", xytext=(5, 0), va="center", color=MUTED)
            continue
        skill, low, high = (value * 100 for value in (skill, low, high))
        ax.barh(y, skill, height=0.59, color=GAIN if low > 0 else "#a1b5c5")
        ax.hlines(y, low, high, color=INK, lw=1)
        ax.vlines((low, high), y - 0.12, y + 0.12, color=INK, lw=1)
        edge = min(skill, low) if skill < 0 else max(skill, high)
        rounded = round(skill, 2)
        label = f"{rounded:+.2f}%".replace("-", "−") if rounded else "0.00%"
        ax.annotate(label, (edge, y), textcoords="offset points",
                    xytext=(-5 if skill < 0 else 5, 0), ha="right" if skill < 0 else "left",
                    va="center", fontsize=8)
    ax.set_yticks(range(len(rows)), labels, fontsize=8 if tall else 10)
    ax.set_ylim(len(rows) - 0.6, -0.4)
    ax.axvline(0, color=MUTED, lw=0.9)
    ax.margins(x=0.24)
    ax.set_xlabel("Skill versus trend-only (%) with 95% confidence intervals")
    ax.grid(axis="x", color=GRID)
    ax.set_axisbelow(True)
    fig.legend(handles=[
        Patch(facecolor=GAIN, label="95% CI above zero"),
        Patch(facecolor="#a1b5c5", label="95% CI reaches zero or below"),
    ], loc="outside lower center", ncols=2, frameon=False, fontsize=9)
    return fig


def scenarios_figure(insights):
    rows = insights["scenarios"]
    if not rows:
        raise ValueError("insights.json contains no weather scenarios.")
    fig, (ax, shares) = plt.subplots(
        1, 2, figsize=(9.4, 4.5), sharey=True, width_ratios=(4.5, 1.5),
        layout="constrained",
    )
    first, last = insights["baseline_years"]
    fig.suptitle(f"Yield sensitivity to weather changes · {first}–{last}", x=0.02, ha="left", weight="bold")
    for y, row in enumerate(rows):
        value = row["median_impact_pct"]
        if value is None:
            ax.annotate("Unavailable", (0, y), xytext=(6, 0), textcoords="offset points", va="center", color=MUTED)
        else:
            ax.barh(y, value, height=0.53, color=LOSS if value < 0 else GAIN)
            rounded = round(value, 2)
            label = f"{rounded:+.2f}%".replace("-", "−") if rounded else "0.00%"
            ax.annotate(label, (value, y),
                        xytext=(-5 if value < 0 else 5, 0), textcoords="offset points",
                        ha="right" if value < 0 else "left", va="center", color=INK)
        share = row["share_out_of_range"]
        shares.text(0.5, y, "—" if share is None else f"{share:.2%}", ha="center", va="center", color=INK)
    labels = []
    for row in rows:
        changes = [
            f"{row['temp_delta_c']:+g} °C" if row["temp_delta_c"] else "",
            f"{row['rain_delta_pct']:+g}% rain" if row["rain_delta_pct"] else "",
        ]
        labels.append(", ".join(filter(None, changes)).replace("-", "−") or row["name"])
    # The paper reports medians over the reliable district–crop–season groups.
    ax.set_yticks(range(len(rows)), labels)
    ax.set_ylim(len(rows) - 0.5, -0.5)
    ax.axvline(0, color=MUTED, lw=0.9)
    ax.grid(axis="x", color=GRID)
    ax.set_axisbelow(True)
    ax.margins(x=0.27)
    ax.set_xlabel("Median yield impact among reliable groups (%)")
    shares.set_title("Mean share outside\ntraining range", size=10)
    shares.set_axis_off()
    return fig


def vulnerability_figure(geo, ranking):
    if geo.empty or geo.geometry.isna().any() or geo.geometry.is_empty.any():
        raise ValueError("districts.geojson must contain non-empty matched district geometries.")
    # Join current ranking values so a boundaries-only GeoJSON can also be used.
    coverage = ranking.merge(geo[DISTRICT], on=DISTRICT, how="left", indicator=True, validate="one_to_one")
    if coverage["_merge"].eq("left_only").any():
        raise ValueError("The vulnerability ranking contains districts missing from districts.geojson.")
    geo = geo[[*DISTRICT, "geometry"]].merge(ranking, on=DISTRICT, how="left", validate="one_to_one")
    has_estimate = geo["impact_pct"].notna()
    fig, ax = plt.subplots(figsize=(6.6, 7.1), layout="constrained")
    fig.suptitle("District vulnerability to warming and drying", weight="bold")
    ax.set_title("+2 °C and 20% less rainfall · Model sensitivity", color=MUTED, size=10)
    # Draw all districts first so the grey category survives even with no ranked districts.
    geo.plot(ax=ax, color=MISSING, linewidth=0.35, edgecolor="#a4adb4")
    legend = [Patch(facecolor=MISSING, edgecolor="#a4adb4", label="No reliable estimate")]
    if has_estimate.any():
        ranked = geo.loc[has_estimate]
        if not all(map(isfinite, ranked["impact_pct"])):
            raise ValueError("vulnerability.csv contains a non-finite district estimate.")
        limit = ranked["impact_pct"].abs().max()
        cmap = LinearSegmentedColormap.from_list("yield impact", [LOSS, "#ffffff", GAIN], N=257)
        if limit:
            norm = TwoSlopeNorm(vmin=-limit, vcenter=0, vmax=limit)
            ranked.plot(column="impact_pct", ax=ax, norm=norm, cmap=cmap,
                        linewidth=0.35, edgecolor="#a4adb4", aspect=None)
            scale = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), ax=ax,
                                 location="bottom", shrink=0.72, pad=0.03)
            scale.set_label("Area-weighted yield impact (%)")
        else:
            ranked.plot(ax=ax, color="white", edgecolor="#a4adb4", linewidth=0.35, aspect=None)
            legend.insert(0, Patch(facecolor="white", edgecolor="#a4adb4", label="0% yield impact"))
    ax.legend(handles=legend, loc="lower left", frameon=False, fontsize=9)
    ax.set_axis_off()
    return fig


def select_curves(curves, requested):
    available = [(crop, feature) for crop, features in curves.items() for feature in features]
    if requested:
        selected = [tuple(value.split(":", 1)) for value in requested]
        if len(set(selected)) != len(selected) or any(pair not in available for pair in selected):
            raise ValueError("Each --curve must name a distinct CROP:FEATURE pair in response_curves.json.")
    else:
        # Prefer report-relevant heat and rainfall features without looking at effect sizes.
        preferred = [("Wheat", "t_max"), ("Rice", "t_max"), ("Maize", "p_tot")]
        by_feature = [(crop, feature) for feature in FEATURE_LABELS for crop in curves if (crop, feature) in available]
        candidates = [pair for pair in [*preferred, *by_feature, *available] if pair in available]
        selected = list(dict.fromkeys(candidates))[:3]
    if not 2 <= len(selected) <= 3:
        raise ValueError("The response figure requires two or three available crop–feature curves.")
    return selected


def curves_figure(curves, selected):
    fig, axes = plt.subplots(1, len(selected), figsize=(3.35 * len(selected), 3.8), sharey=True, layout="constrained")
    fig.suptitle("Crop response to seasonal weather", x=0.02, ha="left", weight="bold")
    peak_effect = 0.0
    for ax, (crop, feature) in zip(axes, selected):
        curve = curves[crop][feature]
        grid, effects = curve["x"], curve["effect_pct"]
        if not grid or len(grid) != len(effects) or not all(map(isfinite, [*grid, *effects])):
            raise ValueError(f"Invalid response curve for {crop} / {feature}.")
        peak_effect = max(peak_effect, max(map(abs, effects)))
        ax.set_title(crop, loc="left", weight="bold", size=11)
        ax.axhline(0, color=MUTED, lw=0.8)
        ax.grid(axis="y", color=GRID)
        ax.set_axisbelow(True)
        ax.plot(grid, effects, color=GAIN, lw=2, marker="o", markersize=2.5)
        ax.set_xlabel(FEATURE_LABELS.get(feature, feature), fontsize=9)
    # Keep negligible changes on a readable, shared scale centered at zero.
    extent = max(0.5, peak_effect * 1.1)
    axes[0].set_ylim(-extent, extent)
    axes[0].set_ylabel("Centered model yield effect (%)")
    return fig


def climate_plots(artifacts, requested):
    insights_dir = artifacts / "insights"
    insights = read_json(insights_dir / "insights.json")
    if insights.get("is_demo") is not False:
        raise ValueError("Report figures require non-demo climate insights.")
    curves = read_json(insights_dir / "response_curves.json")
    selected = select_curves(curves, requested)
    boundaries = insights_dir / "districts.geojson"
    if not boundaries.is_file():
        raise FileNotFoundError(f"Required map input is missing: {boundaries}. Run figures/make_map_data.py first.")
    geo = gpd.read_file(boundaries)
    ranking = pd.read_csv(insights_dir / "vulnerability.csv", usecols=[*DISTRICT, "impact_pct"])
    return {
        "scenarios": lambda: scenarios_figure(insights),
        "map": lambda: vulnerability_figure(geo, ranking),
        "curves": lambda: curves_figure(curves, selected),
    }, selected


def render(artifacts, output, requested, section):
    metrics = read_json(artifacts / "metrics.json")
    if metrics.get("is_demo") is not False:
        raise ValueError("Report figures require non-demo model metrics.")
    plots, selected = {}, []
    if section in ("all", "model"):
        log = read_json(artifacts / "filter_log.json")
        crops = sorted(metrics["per_crop"], key=lambda row: (row["skill"] is None, -(row["skill"] or 0)))
        plots.update({
            "funnel": lambda: funnel_figure(log),
            "per_crop": lambda: skill_figure(crops, "crop", "Hold-out weather skill by crop", tall=True),
            "ablation": lambda: skill_figure(metrics["ablation"], "set", "Hold-out skill by feature set"),
        })
    if section == "climate" or (section == "all" and (artifacts / "insights/insights.json").is_file()):
        climate, selected = climate_plots(artifacts, requested)
        plots.update(climate)
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
        "axes.spines.right": False, "text.color": INK, "axes.labelcolor": INK,
        "xtick.color": MUTED, "ytick.color": MUTED,
    })
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as directory:
        try:
            for name, plot in plots.items():
                fig = plot()
                fig.savefig(Path(directory) / FIGURE_NAMES[name], dpi=150, facecolor="white")
        finally:
            plt.close("all")
        for name in (FIGURE_NAMES[key] for key in plots):
            (Path(directory) / name).replace(output / name)
    return [FIGURE_NAMES[key] for key in plots], selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", type=Path, default=ROOT / "artifacts")
    parser.add_argument("--output", type=Path, default=ROOT / "figures/out")
    parser.add_argument("--section", choices=("all", "model", "climate"), default="all")
    parser.add_argument("--curve", action="append", metavar="CROP:FEATURE", help="Repeat twice or three times.")
    args = parser.parse_args()
    if args.curve and args.section == "model":
        parser.error("--curve requires the climate figures.")
    try:
        names, selected = render(args.artifacts, args.output, args.curve, args.section)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Cannot make report figures. {error}\n")
    for name in names:
        print(f"Wrote {args.output / name}")
    if selected:
        print("Response curves: " + ", ".join(f"{crop} / {feature}" for crop, feature in selected))
    elif args.section == "all":
        print("Climate figures are pending insights/insights.json.")


if __name__ == "__main__":
    main()
