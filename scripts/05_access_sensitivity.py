"""
Step 5: recompute Level 2 access under the pre-registered station access rules
(analysis/station_access_rules.md).

Same block groups, centroids, walking network, and one-mile buffer as step 3.
Output: data/processed/bg_access_scenarios.csv
"""
import sys
import time
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import geopandas as gpd
import osmnx as ox

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))
from config import RAW, PROCESSED

spec = importlib.util.spec_from_file_location("am", ROOT / "scripts" / "03_access_metrics.py")
am = importlib.util.module_from_spec(spec); spec.loader.exec_module(am)

t0 = time.time()
G = ox.load_graphml(RAW / "walk_buffered.graphml")
crs = G.graph["crs"]
print(f"walk graph loaded: {time.time() - t0:.0f}s", flush=True)

bg = gpd.read_file(PROCESSED / "blockgroups.geojson").to_crs(crs)
cent = gpd.GeoDataFrame(geometry=bg.geometry.centroid, crs=crs)
bg_nodes, bg_snap = am.snap(G, cent)

st = gpd.read_file(PROCESSED / "stations.geojson").to_crs(crs)
st = st[st.has_l2 & st.in_main_buffer].copy()
st["id"] = st["id"].astype(int)
acc = pd.read_csv(PROCESSED / "station_access.csv")
st = st.merge(acc[["id", "access_category", "has_j1772"]], on="id", how="left")

scenarios = {
    "S0": st,
    "S1": st[st.access_category == "24/7 unrestricted"],
    "S1u": st[st.access_category.isin(["24/7 unrestricted", "unknown", "unmatched"])],
    "S2": st[(st.access_category == "24/7 unrestricted") & st.has_j1772],
}
out = pd.DataFrame({"GEOID": bg.GEOID})
for name, s in scenarios.items():
    s, nodes, _ = am.snap_stations(G, s, name)
    out[f"walk_l2_m_{name}"] = am.nearest_distance(G, nodes, bg_nodes, "length") + bg_snap
    ports = am.ports_within(G, nodes, s.ev_level2_evse_num.to_numpy(), bg_nodes, [800])
    out[f"l2_ports_800_{name}"] = ports[800]
    print(f"{name}: {len(s)} stations, {time.time() - t0:.0f}s", flush=True)

out.to_csv(PROCESSED / "bg_access_scenarios.csv", index=False)
print("saved", flush=True)
