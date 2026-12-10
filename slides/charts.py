"""Draw the deck's charts as PNGs for the Google Slides version.

Google Slides drops the category labels of imported PowerPoint charts, so the copy that goes
into the class's Google Slides deck uses these images (build with CHART_IMG=1). Sizes match the
chart boxes in build.js. Run from slides/: python3 charts.py
"""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

for f in font_manager.findSystemFonts():
    if "LiberationSans" in f:
        font_manager.fontManager.addfont(f)
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 11, "axes.edgecolor": "#A2A9B1",
                     "axes.linewidth": 0.75, "xtick.color": "#54595D", "ytick.color": "#54595D",
                     "axes.labelcolor": "#54595D", "axes.spines.top": False, "axes.spines.right": False})
DK1, DK2, GRID, RED, BLUE, GREY = "#202122", "#54595D", "#EAECF0", "#D73333", "#3366CC", "#A2A9B1"
D = json.load(open("deck_data.json"))
os.makedirs("img", exist_ok=True)


def save(fig, name):
    fig.savefig(f"img/{name}.png", dpi=300, facecolor="white")
    plt.close(fig)


def grid(ax):
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


# Slide 2: automated share of all Wikipedia views, monthly. Box 2.85 x 2.85 in.
fig, ax = plt.subplots(figsize=(2.85, 2.85))
lab, val = D["monthly"]["labels"], D["monthly"]["share"]
ax.plot(range(len(val)), val, color=RED, linewidth=1.75)
ticks = [i for i, l in enumerate(lab) if l.endswith("-01")]
ax.set_xticks(ticks, [lab[i][:4] for i in ticks], fontsize=9)
ax.set_ylim(0, 50)
ax.set_yticks(range(0, 51, 10))
ax.tick_params(axis="y", labelsize=9)
grid(ax)
ax.set_title("Automated share of all Wikipedia\nviews, monthly (%)", fontsize=10, color=DK2)
fig.tight_layout(pad=0.3)
save(fig, "monthly_share")

# Slide 5: ghost share by page type. Box 5.0 x 3.45 in.
fig, ax = plt.subplots(figsize=(5.0, 3.45))
cats, vals = ["Landmarks", "Transit stations", "Cities", "Neighborhoods"], [2.7, 2.2, 0.65, 0.2]
y = list(range(len(cats)))[::-1]
ax.barh(y, vals, color=RED, height=0.62)
for yi, v in zip(y, vals):
    ax.text(v + 0.05, yi, f"{v:g}%", va="center", fontsize=13, color=DK1)
ax.set_yticks(y, cats, fontsize=13)
ax.set_xlim(0, 3.5)
ax.set_xticks([0, 1, 2, 3])
ax.grid(axis="x", color=GRID, linewidth=0.6)
ax.set_axisbelow(True)
ax.tick_params(axis="y", length=0)
ax.set_title("Ghost share by page type (%)", fontsize=12, color=DK2)
fig.tight_layout(pad=0.3)
save(fig, "ghost_by_type")

# Supplemental: weekly automated share of our pages under the new filter. Box 4.7 x 3.9 in.
fig, ax = plt.subplots(figsize=(4.7, 3.9))
wk = ["3/21", "3/28", "4/4", "4/11", "4/18", "4/25", "5/2", "5/9", "5/16", "5/23"]
sv = D["weekly"]["share"][:10]
ax.plot(range(10), sv, color=RED, linewidth=2.5, marker="o", markersize=5)
for i, v in enumerate(sv):
    ax.text(i, v + 0.8, f"{v:.1f}", ha="center", fontsize=10, color=DK1)
ax.set_xticks(range(10), wk, fontsize=10)
ax.set_ylim(0, 25)
ax.set_yticks(range(0, 26, 5))
grid(ax)
ax.set_title("Our pages, new filter: automated share by week (%)", fontsize=12, color=DK2)
fig.tight_layout(pad=0.3)
save(fig, "weekly_share")

# Supplemental: desktop share on a usual day, a real event and a suspect spike. Box 4.3 x 1.95 in.
fig, ax = plt.subplots(figsize=(4.3, 1.95))
series = [("Usual day", [45, 44], GREY), ("Real event", [34, 40], BLUE), ("Suspect spike", [1, 10], RED)]
wd = 0.26
for k, (name, v, c) in enumerate(series):
    xs = [i + (k - 1) * wd for i in range(2)]
    ax.bar(xs, v, width=wd, color=c, label=name)
    for x, vv in zip(xs, v):
        ax.text(x, vv + 1.5, f"{vv}%", ha="center", fontsize=9, color=DK1)
ax.set_xticks([0, 1], ["Townsville", "Naypyidaw"], fontsize=10)
ax.set_ylim(0, 60)
ax.set_yticks([0, 20, 40, 60])
ax.tick_params(axis="y", labelsize=9)
grid(ax)
ax.set_title("Share of views from desktop (%)", fontsize=10, color=DK2)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=3, frameon=False, fontsize=9, handlelength=0.8, columnspacing=1.0)
fig.tight_layout(pad=0.3)
save(fig, "desktop_share")
print("wrote img/*.png")
