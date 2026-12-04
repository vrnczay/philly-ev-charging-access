"""Build the step-by-step maps for the home page and the analysis pages.

Each map uses the same frame and adds one layer of the argument:
  1. potential need (vehicle households on parcels without a garage) per km2
  2. existing public Level 2 stations and the block groups they cover (800 m walk)
  3. one random placement of the same number of sites (the draw closest to the median)
  4. job density and commercial corridors, the strongest correlates of station location
  5. coverage after 100 need-targeted corridor sites added to the existing network

Run after scripts/07_need_supply_siting.py and scripts/08_feasibility_covariates.py.
Output: images/steps/step1.png ... step5.png
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, BoundaryNorm, to_hex
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))
from config import PROCESSED, CRS_M
from utils import load_bg, load_stations
from style import SEQ, TEAL, ORANGE, NAVY, MUSTARD

OUT = ROOT / "images" / "steps"
OUT.mkdir(parents=True, exist_ok=True)
NA = "#ECECEA"
GREY = LinearSegmentedColormap.from_list("grey", ["#D3D3CF", "#858581"])

all_bg = load_bg(universe_only=False).to_crs(CRS_M)
bg = load_bg().to_crs(CRS_M)
nd = pd.read_csv(PROCESSED / "bg_need.csv", dtype={"GEOID": str})
ex = pd.read_csv(PROCESSED / "benchmark_example_bg.csv", dtype={"GEOID": str})
fe = pd.read_csv(PROCESSED / "bg_feasibility.csv", dtype={"GEOID": str})
g = bg[["GEOID", "ALAND", "geometry"]].merge(nd[["GEOID", "need"]], on="GEOID") \
      .merge(ex, on="GEOID").merge(fe[["GEOID", "jobs"]], on="GEOID")
km2 = g.ALAND / 1e6
g["need_dens"] = g.need / km2
g["jobs_dens"] = g.jobs / km2

st = load_stations()
st = st[st.in_main_buffer & st.has_l2].to_crs(CRS_M)
rnd = pd.read_csv(PROCESSED / "benchmark_example_sites.csv")
rnd = gpd.GeoDataFrame(geometry=gpd.points_from_xy(rnd.lon, rnd.lat), crs=4326).to_crs(CRS_M)
ss = pd.read_csv(PROCESSED / "siting_sites.csv")
ss = ss[(ss.rule == "Need-targeted, corridors") & (ss["rank"] <= 100)]
new = gpd.GeoDataFrame(geometry=gpd.points_from_xy(ss.lon, ss.lat), crs=4326).to_crs(CRS_M)
corr = gpd.read_file(PROCESSED / "commercial_corridors.geojson").to_crs(CRS_M)

# need classes (quintiles), shared by every map
q = np.quantile(g.need_dens, [0, .2, .4, .6, .8, 1])
need_lab = [f"{q[i]:,.0f} to {q[i + 1]:,.0f}" for i in range(5)]
need_cls = np.clip(np.searchsorted(q, g.need_dens, side="right") - 1, 0, 4)
teal5 = [to_hex(SEQ(x)) for x in (0.08, 0.3, 0.5, 0.72, 0.95)]
grey5 = [to_hex(GREY(x)) for x in (0.0, 0.25, 0.5, 0.75, 1.0)]
minx, miny, maxx, maxy = all_bg.total_bounds


def base(colors):
    fig, ax = plt.subplots(figsize=(7, 8.4))
    all_bg.plot(ax=ax, color=NA, edgecolor="white", linewidth=0.15)
    for k in range(5):
        g[need_cls == k].plot(ax=ax, color=colors[k], edgecolor="white", linewidth=0.15)
    ax.set_xlim(minx - 500, maxx + 500); ax.set_ylim(miny - 500, maxy + 500)
    ax.set_axis_off()
    return fig, ax


def dot(color, label, marker="o", size=6):
    return Line2D([0], [0], marker=marker, color="none", markerfacecolor=color,
                  markeredgecolor="white", markersize=size, label=label)


def save(fig, ax, handles, name, title=None):
    ax.legend(handles=handles, loc="lower right", frameon=False, fontsize=8, labelcolor=NAVY,
              title=title, title_fontsize=8.5, alignment="left")
    fig.savefig(OUT / name, dpi=170, bbox_inches="tight", transparent=True)
    plt.close(fig)
    print("saved", name)


need_handles = [Patch(facecolor=c, label=l) for c, l in zip(teal5, need_lab)]
grey_handle = Patch(facecolor=grey5[3], label="Not covered (shade = need)")
na_handle = Patch(facecolor=NA, label="Not analyzed (few or no homes)")

# 1. need
fig, ax = base(teal5)
save(fig, ax, need_handles + [na_handle], "step1.png",
     title="Need households per km²")

# 2. existing coverage
fig, ax = base(grey5)
g[g.covered_existing].plot(ax=ax, color=TEAL, edgecolor="white", linewidth=0.15)
st.plot(ax=ax, color=NAVY, markersize=6, edgecolor="white", linewidth=0.4, zorder=5)
save(fig, ax, [Patch(facecolor=TEAL, label="Covered by today's stations"), grey_handle,
               dot(NAVY, "Public Level 2 station"), na_handle], "step2.png",
     title="Port within a 2,625 ft walk")

# 3. random placement of the same number of sites
fig, ax = base(grey5)
g[g.covered_random_example].plot(ax=ax, color=MUSTARD, edgecolor="white", linewidth=0.15)
rnd.plot(ax=ax, color=NAVY, markersize=10, marker="x", linewidth=0.9, zorder=5)
save(fig, ax, [Patch(facecolor=MUSTARD, label="Covered by a random layout"), grey_handle,
               Line2D([0], [0], marker="x", color="none", markeredgecolor=NAVY, markersize=6,
                      label="Random site (same number as today)"), na_handle], "step3.png",
     title="One random draw near the median")

# 4. job density and corridors
jq = np.quantile(g.jobs_dens, [0, .2, .4, .6, .8, 1])
jcls = np.clip(np.searchsorted(jq, g.jobs_dens, side="right") - 1, 0, 4)
fig, ax = plt.subplots(figsize=(7, 8.4))
all_bg.plot(ax=ax, color=NA, edgecolor="white", linewidth=0.15)
for k in range(5):
    g[jcls == k].plot(ax=ax, color=grey5[k], edgecolor="white", linewidth=0.15)
corr.plot(ax=ax, facecolor="none", edgecolor=TEAL, linewidth=0.7, zorder=4)
st.plot(ax=ax, color=NAVY, markersize=6, edgecolor="white", linewidth=0.4, zorder=5)
ax.set_xlim(minx - 500, maxx + 500); ax.set_ylim(miny - 500, maxy + 500); ax.set_axis_off()
jlab = [f"{jq[i]:,.0f} to {jq[i + 1]:,.0f}" for i in range(5)]
save(fig, ax, [Patch(facecolor=c, label=l) for c, l in zip(grey5, jlab)]
     + [Patch(facecolor="none", edgecolor=TEAL, label="Commercial corridor"),
        dot(NAVY, "Public Level 2 station"), na_handle], "step4.png",
     title="Jobs per km²")

# 5. need-targeted siting
fig, ax = base(grey5)
g[g.covered_need100_corridors & ~g.covered_existing].plot(ax=ax, color=ORANGE, edgecolor="white", linewidth=0.15)
g[g.covered_existing].plot(ax=ax, color=TEAL, edgecolor="white", linewidth=0.15)
st.plot(ax=ax, color=NAVY, markersize=6, edgecolor="white", linewidth=0.4, zorder=5)
new.plot(ax=ax, color=ORANGE, markersize=20, marker="D", edgecolor="white", linewidth=0.6, zorder=6)
save(fig, ax, [Patch(facecolor=TEAL, label="Covered today"),
               Patch(facecolor=ORANGE, label="Newly covered by 100 sites"), grey_handle,
               dot(ORANGE, "Need-targeted corridor site", marker="D", size=7),
               dot(NAVY, "Public Level 2 station"), na_handle], "step5.png",
     title="Existing network + 100 new sites")
