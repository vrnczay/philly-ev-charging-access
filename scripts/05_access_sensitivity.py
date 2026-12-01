"""
Step 5: recompute Level 2 access under the pre-registered station access rules
(analysis/station_access_rules.md).

Same block groups, centroids, walking network, and one-mile buffer as step 3.
Uses a compact copy of the walk network (scripts/graph_to_npz.py) and SciPy's
shortest-path routines; scenario S0 reproduces step 3 as a check.

Output: data/processed/bg_access_scenarios.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import geopandas as gpd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))
from config import RAW, PROCESSED

g = np.load(RAW / "walk_buffered.npz")
ids = g["ids"]; idx = {n: i for i, n in enumerate(ids)}
u = np.array([idx[n] for n in g["u"]]); v = np.array([idx[n] for n in g["v"]])
df = pd.DataFrame({"u": u, "v": v, "w": g["length"]}).groupby(["u", "v"]).w.min().reset_index()
N = len(ids)
A = csr_matrix((df.w, (df.u, df.v)), shape=(N, N))
tree = cKDTree(np.c_[g["x"], g["y"]])
CRS = 32618  # graph is projected to UTM zone 18N

bg = gpd.read_file(PROCESSED / "blockgroups.geojson").to_crs(CRS)
cent = bg.geometry.centroid
bg_snap, bg_node = tree.query(np.c_[cent.x, cent.y])

st = gpd.read_file(PROCESSED / "stations.geojson").to_crs(CRS)
st = st[st.has_l2 & st.in_main_buffer].copy()
st["id"] = st["id"].astype(int)
acc = pd.read_csv(PROCESSED / "station_access.csv")
st = st.merge(acc[["id", "access_category", "has_j1772"]], on="id", how="left")
st_snap, st_node = tree.query(np.c_[st.geometry.x, st.geometry.y])
st["node"] = st_node
st = st[st_snap <= 300]

scenarios = {
    "S0": st,
    "S1": st[st.access_category == "24/7 unrestricted"],
    "S1u": st[st.access_category.isin(["24/7 unrestricted", "unknown", "unmatched"])],
    "S2": st[(st.access_category == "24/7 unrestricted") & st.has_j1772],
}
# Post hoc (exploratory, added after spot checks): S1 without sites whose overnight
# public use is doubtful on inspection (garage closed weekends, gated apartment
# community, hospital visitors-only garage). All stations at those addresses.
SPOT_FAIL_ADDR = ["3423 North 15th Street", "100 W. Oxford Street", "1200 West Tabor Road"]
scenarios["S3"] = scenarios["S1"][~scenarios["S1"].street_address.isin(SPOT_FAIL_ADDR)]
out = pd.DataFrame({"GEOID": bg.GEOID})
for name, s in scenarios.items():
    src = np.unique(s.node.to_numpy())
    d, _, nearest = dijkstra(A, directed=True, indices=src, min_only=True, return_predecessors=True)
    out[f"walk_l2_m_{name}"] = d[bg_node] + bg_snap
    # id of one station at the nearest station node (for spot checks)
    node_to_id = s.groupby("node").id.first()
    out[f"nearest_station_{name}"] = node_to_id.reindex(nearest[bg_node]).to_numpy()
    ports = s.groupby("node").ev_level2_evse_num.sum()
    tot = np.zeros(len(bg))
    nodes = ports.index.to_numpy()
    for i in range(0, len(nodes), 25):
        D = dijkstra(A, directed=True, indices=nodes[i:i + 25], limit=800)
        tot += ((D[:, bg_node] <= 800) * ports.to_numpy()[i:i + 25, None]).sum(axis=0)
    out[f"l2_ports_800_{name}"] = tot
    print(f"{name}: {len(s)} stations", flush=True)

out.to_csv(PROCESSED / "bg_access_scenarios.csv", index=False)
ref = pd.read_csv(PROCESSED / "bg_access_scenarios.csv", dtype={"GEOID": str}).merge(
    gpd.read_file(PROCESSED / "bg_access.geojson")[["GEOID", "walk_l2_m", "l2_ports_800"]], on="GEOID")
print("S0 check, max abs diff walk (m):", (ref.walk_l2_m_S0 - ref.walk_l2_m).abs().max().round(1),
      "| ports:", (ref.l2_ports_800_S0 - ref.l2_ports_800).abs().max())
