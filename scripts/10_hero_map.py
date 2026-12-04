"""Dark background map for the home page hero.

Block groups are shaded by potential need per km2 (same quintiles as the step maps),
today's public Level 2 stations are white dots, and the first 100 need-targeted
corridor sites are orange diamonds. The image has a transparent background so it
sits on the navy hero.

Run after scripts/07_need_supply_siting.py.
Output: images/hero_dark.png
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_hex

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))
from config import PROCESSED, CRS_M
from utils import load_bg, load_stations
from style import TEAL, ORANGE

all_bg = load_bg(universe_only=False).to_crs(CRS_M)
bg = load_bg().to_crs(CRS_M)
nd = pd.read_csv(PROCESSED / "bg_need.csv", dtype={"GEOID": str})
g = bg[["GEOID", "ALAND", "geometry"]].merge(nd[["GEOID", "need"]], on="GEOID")
g["need_dens"] = g.need / (g.ALAND / 1e6)

st = load_stations()
st = st[st.in_main_buffer & st.has_l2].to_crs(CRS_M)
ss = pd.read_csv(PROCESSED / "siting_sites.csv")
ss = ss[(ss.rule == "Need-targeted, corridors") & (ss["rank"] <= 100)]
new = gpd.GeoDataFrame(geometry=gpd.points_from_xy(ss.lon, ss.lat), crs=4326).to_crs(CRS_M)

q = np.quantile(g.need_dens, [0, .2, .4, .6, .8, 1])
cls = np.clip(np.searchsorted(q, g.need_dens, side="right") - 1, 0, 4)
ramp = LinearSegmentedColormap.from_list("night", ["#1A2C4E", "#1D4A5C", "#14706A", TEAL])
cols = [to_hex(ramp(x)) for x in np.linspace(0, 1, 5)]

fig, ax = plt.subplots(figsize=(8, 9))
all_bg.plot(ax=ax, color="#172743", edgecolor="#0B1830", linewidth=0.25)
for k in range(5):
    g[cls == k].plot(ax=ax, color=cols[k], edgecolor="#0B1830", linewidth=0.25)
st.plot(ax=ax, color="#FFFFFF", markersize=7, alpha=0.9, linewidth=0, zorder=5)
new.plot(ax=ax, color=ORANGE, markersize=16, marker="D", edgecolor="#0B1830", linewidth=0.5, zorder=6)
minx, miny, maxx, maxy = all_bg.total_bounds
ax.set_xlim(minx - 300, maxx + 300); ax.set_ylim(miny - 300, maxy + 300)
ax.set_axis_off()
fig.savefig(ROOT / "images" / "hero_dark.png", dpi=170, bbox_inches="tight", pad_inches=0, transparent=True)
print("saved hero_dark.png")
