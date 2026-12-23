"""Draws chart.png from results/results.json."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).parent
INK, GRID, PAPER = "#141214", "#d6d6d2", "#f1f1ef"
RATINGS = {"Green": "#1d9a4b", "Amber/Green": "#8fae1b", "Amber": "#f0a30a", "Amber/Red": "#ea6a12", "Red": "#d3160f"}
plt.rcParams.update({"font.family": ["Segoe UI", "Arial", "DejaVu Sans"], "text.color": INK})

data = json.loads((HERE / "results/results.json").read_text())
by, overall = data["by_rating"], data["slip_overall"]["rate"]

fig = plt.figure(figsize=(12, 7.6), facecolor=PAPER)
fig.text(.05, .885, "Even with a green rating, about 1 in 5 slipped", size=32, weight="bold")
fig.text(.05, .823, "How often the end date had slipped by 90+ days a year later. Lines show the 95% interval", size=19)

ax = fig.add_axes([.09, .15, .86, .62], facecolor=PAPER)
ax.set_xlim(-.5, 4.5)
ax.set_ylim(0, .5)
for level in (0, .1, .2, .3, .4, .5):
    ax.axhline(level, color=GRID, lw=1.2, zorder=0)
    ax.text(-.56, level, f"{level:.0%}", size=17, ha="right", va="center_baseline")
ax.axhline(overall, color=INK, lw=1.5, ls=(0, (6, 4)), zorder=1)
ax.text(1, overall + .014, f"All reports {overall:.0%}", size=17, ha="center")
for x, (name, colour) in enumerate(RATINGS.items()):
    r = by[name]
    ax.plot([x, x], [r["lo"], r["hi"]], color=INK, lw=3, solid_capstyle="round", zorder=2)
    ax.scatter(x, r["rate"], s=620, color=colour, edgecolor=PAPER, linewidth=3, zorder=3)
    above = r["rate"] > overall                                 # keep the number off the dashed line
    ax.text(x + .13, r["rate"] + (.01 if above else -.01), f"{r['rate']:.0%}", size=22, weight="bold", va="bottom" if above else "top")
    ax.text(x, -.035, name, size=20, weight="bold", ha="center", va="top")
    ax.text(x, -.075, f"{r['n']} reports", size=16, ha="center", va="top")
ax.set_axis_off()

fig.savefig(HERE / "chart.png", dpi=200)
