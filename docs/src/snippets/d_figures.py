# figures/make_figures.py  (Role D) -- every report and slide figure, read from the artefacts only
import json
from pathlib import Path
import geopandas as gpd, matplotlib.pyplot as plt, pandas as pd

ART = Path("artifacts"); INS = ART / "insights"; OUT = Path("figures/out"); OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"figure.dpi": 150, "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
m = json.load(open(ART / "metrics.json", encoding="utf-8"))
assert not m.get("is_demo"), "refusing to make report figures from demo artefacts"


def save(fig, name):
    fig.tight_layout(); fig.savefig(OUT / f"{name}.png"); plt.close(fig); print("wrote", name)


# Fig 1 - data funnel (Ch. 4)
f = json.load(open(ART / "filter_log.json"))
steps = [(k, v) for k, v in f.items() if isinstance(v, (int, float))]
fig, ax = plt.subplots(figsize=(6, 3))
ax.barh([k for k, _ in steps][::-1], [v for _, v in steps][::-1], color="#2a78d6")
for i, (_, v) in enumerate(steps[::-1]):
    ax.text(v, i, f" {v:,}", va="center")
ax.set_xlabel("rows remaining"); save(fig, "fig1_funnel")

# Fig 2 - per-crop skill with CI (Ch. 5.1)
pc = pd.DataFrame(m["per_crop"]).sort_values("skill")
fig, ax = plt.subplots(figsize=(6, 0.3 * len(pc) + 1))
err = [pc.skill - pc.ci.str[0], pc.ci.str[1] - pc.skill]
ax.barh(pc.crop, pc.skill, xerr=err, color="#2a78d6", ecolor="#555", capsize=2)
ax.axvline(0, color="k", lw=0.8); ax.set_xlabel("skill vs trend-only (95% CI)"); save(fig, "fig2_per_crop")

# Fig 3 - ablation (Ch. 5.1)
ab = pd.DataFrame(m["ablation"])
fig, ax = plt.subplots(figsize=(5, 2.5))
ax.bar(ab.set, ab.skill, yerr=[ab.skill - ab.ci.str[0], ab.ci.str[1] - ab.skill], color="#2a78d6", capsize=3)
ax.axhline(0, color="k", lw=0.8); ax.set_ylabel("skill"); save(fig, "fig3_ablation")

if (INS / "insights.json").exists():
    ins = json.load(open(INS / "insights.json", encoding="utf-8"))
    # Fig 4 - scenario impacts (Ch. 5.2)
    sc = pd.DataFrame(ins["scenarios"])
    fig, ax = plt.subplots(figsize=(5, 2.5))
    ax.bar(sc.name, sc.median_impact_pct, color=["#d6604d" if v < 0 else "#4393c3" for v in sc.median_impact_pct])
    ax.axhline(0, color="k", lw=0.8); ax.set_ylabel("median yield impact (%)"); save(fig, "fig4_scenarios")
    # Fig 5 - vulnerability map (Ch. 5.2, slides)
    g = gpd.read_file(INS / "districts.geojson")
    lim = g.impact_pct.abs().max()
    ax = g.plot(column="impact_pct", cmap="RdBu", vmin=-lim, vmax=lim, legend=True, figsize=(5, 6),
                missing_kwds={"color": "#ddd"}, linewidth=0.1, edgecolor="white")
    ax.set_axis_off(); ax.set_title("Yield impact, +2 °C and rain -20% (%)"); save(ax.figure, "fig5_map")
    # Fig 6 - response curves (Ch. 5.2)
    cv = json.load(open(INS / "response_curves.json"))
    feats = ins["curves"]["features"][:3]
    fig, axs = plt.subplots(1, len(feats), figsize=(3 * len(feats), 2.6), sharey=True)
    for ax, feat in zip(axs, feats):
        for crop in list(cv)[:4]:
            if feat in cv[crop]:
                ax.plot(cv[crop][feat]["x"], cv[crop][feat]["effect_pct"], label=crop)
        ax.axhline(0, color="k", lw=0.6); ax.set_xlabel(feat)
    axs[0].set_ylabel("yield effect (%)"); axs[-1].legend(fontsize=7); save(fig, "fig6_curves")
