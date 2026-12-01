"""Build the home page hero map: walking distance to Level 2, candidate areas, and stations.

Run after the notebooks (needs data/processed/bg_clusters.csv). Output: images/hero_map.png
"""
import sys
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))
from config import PROCESSED
from utils import load_bg, load_stations
from style import SEQ, ORANGE, NAVY

bg = load_bg().to_crs(32618)
cl = pd.read_csv(PROCESSED / "bg_clusters.csv", dtype={"GEOID": str})
bg = bg.merge(cl[["GEOID", "profile"]], on="GEOID", how="left")
st = load_stations()
st = st[st.in_main_buffer & st.has_l2].to_crs(32618)

all_bg = load_bg(universe_only=False).to_crs(32618)
fig, ax = plt.subplots(figsize=(7, 8.4))
all_bg.plot(ax=ax, color="#ECECEA", edgecolor="white", linewidth=0.15)
is_cand = bg.profile == "Far, few garages, lower income"
bg[~is_cand].plot(column="walk_l2_m", cmap=SEQ, scheme="quantiles", k=5, ax=ax,
                  edgecolor="white", linewidth=0.15)
bg[is_cand].plot(ax=ax, color=ORANGE, edgecolor="white", linewidth=0.15)
st.plot(ax=ax, color=NAVY, markersize=6, edgecolor="white", linewidth=0.4, zorder=5)

minx, miny, maxx, maxy = bg.total_bounds
ax.set_xlim(minx - 500, maxx + 500); ax.set_ylim(miny - 500, maxy + 500)
ax.set_axis_off()
handles = [
    Patch(facecolor="#ECECEA", label="Not analyzed (few or no homes)"),
    Patch(facecolor=SEQ(0.15), label="Short walk to Level 2"),
    Patch(facecolor=SEQ(0.9), label="Long walk to Level 2"),
    Patch(facecolor=ORANGE, label="Candidate areas for review"),
    Line2D([0], [0], marker="o", color="none", markerfacecolor=NAVY, markeredgecolor="white",
           markersize=6, label="Public Level 2 station"),
]
ax.legend(handles=handles, loc="lower right", frameon=False, fontsize=9, labelcolor=NAVY)
out = ROOT / "images" / "hero_map.png"
fig.savefig(out, dpi=200, bbox_inches="tight", transparent=True)
print("saved", out)
