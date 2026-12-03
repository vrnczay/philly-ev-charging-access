"""Build the home page hero map: walking distance to Level 2 (same classes as page 2),
public Level 2 stations, the first 100 need-targeted corridor sites (orange), and City Hall.

Run after scripts/07_need_supply_siting.py (needs data/processed/siting_sites.csv).
Output: images/hero_map.png
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.colors import to_hex
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from shapely.geometry import Point

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))
from config import PROCESSED
from utils import load_bg, load_stations
from style import SEQ, ORANGE, NAVY

all_bg = load_bg(universe_only=False).to_crs(32618)
bg = load_bg().to_crs(32618)
ss = pd.read_csv(PROCESSED / "siting_sites.csv")
ss = ss[(ss.rule == "Need-targeted, corridors") & (ss["rank"] <= 100)]
new_sites = gpd.GeoDataFrame(geometry=gpd.points_from_xy(ss.lon, ss.lat), crs=4326).to_crs(32618)
st = load_stations()
st = st[st.in_main_buffer & st.has_l2].to_crs(32618)
city_hall = gpd.GeoSeries([Point(-75.1636, 39.9524)], crs=4326).to_crs(32618).iloc[0]

labels = ["2,625 ft or less", "2,625 ft to 1 mile", "1 to 2 miles", "More than 2 miles"]
teal4 = [to_hex(SEQ(x)) for x in (0.15, 0.45, 0.7, 0.95)]
cls = pd.cut(bg.walk_l2_m, [0, 800, 1609, 3219, np.inf], labels=labels)

fig, ax = plt.subplots(figsize=(7, 8.4))
all_bg.plot(ax=ax, color="#ECECEA", edgecolor="white", linewidth=0.15)
for lab, col in zip(labels, teal4):
    bg[cls == lab].plot(ax=ax, color=col, edgecolor="white", linewidth=0.15)
new_sites.plot(ax=ax, color=ORANGE, markersize=22, marker="D", edgecolor="white", linewidth=0.6, zorder=6)
st.plot(ax=ax, color=NAVY, markersize=6, edgecolor="white", linewidth=0.4, zorder=5)
ax.scatter(city_hall.x, city_hall.y, marker="*", s=260, color="#FFD23F", edgecolor=NAVY,
           linewidth=1.2, zorder=6)
ax.annotate("City Hall", (city_hall.x, city_hall.y), xytext=(10, -14), textcoords="offset points",
            fontsize=9, fontweight="bold", color=NAVY, zorder=6,
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.85))

minx, miny, maxx, maxy = all_bg.total_bounds
ax.set_xlim(minx - 500, maxx + 500); ax.set_ylim(miny - 500, maxy + 500)
ax.set_axis_off()
handles = ([Patch(facecolor=c, label=f"Walk to Level 2: {l}") for l, c in zip(labels, teal4)]
           + [Line2D([0], [0], marker="D", color="none", markerfacecolor=ORANGE, markeredgecolor="white",
                     markersize=7, label="First 100 need-targeted sites"),
              Patch(facecolor="#ECECEA", label="Not analyzed (few or no homes)"),
              Line2D([0], [0], marker="o", color="none", markerfacecolor=NAVY, markeredgecolor="white",
                     markersize=6, label="Public Level 2 station"),
              Line2D([0], [0], marker="*", color="none", markerfacecolor="#FFD23F", markeredgecolor=NAVY,
                     markersize=12, label="City Hall")])
ax.legend(handles=handles, loc="lower right", frameon=False, fontsize=8, labelcolor=NAVY)
out = ROOT / "images" / "hero_map.png"
fig.savefig(out, dpi=200, bbox_inches="tight", transparent=True)
print("saved", out)
