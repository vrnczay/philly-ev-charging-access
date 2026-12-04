"""
Step 7: need, supply relative to need, and siting scenarios under a budget.

A. Need, defined without charger locations:
   vehicle households  = households x (1 - zero-vehicle share)
   need                = vehicle households x (1 - garage share)
   (estimated households with a vehicle on parcels without a garage, where home
   charging may be constrained)
B. Supply relative to need:
   - coverage: is any public Level 2 port within an 800 m walk of the block group?
   - two-step floating catchment (2SFCA): ports per 1,000 need households
   - benchmark: need covered by the existing station sites compared with the
     same number of sites placed at random (any street node, or corridor nodes)
     and with a greedy need-maximizing placement
C. Siting rules for new curbside sites, evaluated on outcomes:
   need-greedy (any street node), need-greedy on commercial corridors,
   revenue-greedy on corridors (an operator's view), farthest-first,
   lowest-income-first, random corridor nodes.

Walking distances use the same network, centroids, stations, and 800 m cutoff as
steps 3 and 5. Coverage is measured from the network node nearest each block
group centroid, as for l2_ports_800.

Outputs (data/processed/):
  bg_need.csv, benchmark_draws.csv, siting_curves.csv, siting_sites.csv,
  candidate_scores.csv, bg_siting.csv, robustness_need.csv,
  benchmark_example_sites.csv, benchmark_example_bg.csv (for the step maps),
  commercial_corridors.geojson (downloaded if missing)
"""
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import geopandas as gpd
import shapely
from scipy.sparse import csr_matrix, csc_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))
from config import RAW, PROCESSED, CRS_M

RNG = np.random.default_rng(6720)
CUTOFF = 800            # main walking catchment (m)
MAX_CUTOFF = 1200       # largest catchment, for sensitivity
N_MAX = 800             # ChargePHL's stated total of public stations
PORTS_PER_SITE = 2      # dual-port curbside pedestal (assumption)
N_DRAWS = 300
CORRIDOR_SNAP_M = 20    # street nodes within 20 m of a corridor polygon

# ---------------------------------------------------------------- network
g = np.load(RAW / "walk_buffered.npz")
ids = g["ids"]; idx = {n: i for i, n in enumerate(ids)}
u = np.array([idx[n] for n in g["u"]]); v = np.array([idx[n] for n in g["v"]])
e = pd.DataFrame({"u": u, "v": v, "w": g["length"]}).groupby(["u", "v"]).w.min().reset_index()
N = len(ids)
A = csr_matrix((e.w, (e.u, e.v)), shape=(N, N))
AT = A.T.tocsr()
nx, ny = g["x"], g["y"]
tree = cKDTree(np.c_[nx, ny])

# ---------------------------------------------------------------- block groups
bga = gpd.read_file(PROCESSED / "bg_access.geojson").to_crs(CRS_M)
city = shapely.union_all(bga.geometry.values)
bg = bga[bga.in_universe].reset_index(drop=True)
cent = bg.geometry.centroid
_, bg_node = tree.query(np.c_[cent.x, cent.y])
nb = len(bg)

bg["veh_hh"] = bg.households * (1 - bg.zero_veh_share)
bg["need"] = bg.veh_hh * (1 - bg.garage_share)
bg["need_attached"] = bg.veh_hh * bg.attached_share

# Current EV adoption (sensitivity only): PennDOT plug-in registrations (BEV + PHEV)
# as a share of all registrations by ZIP code, 2026 Q1, area-weighted to block groups.
EV_ZIP = RAW.parent / "cache" / "penndot_ev_zip_191.geojson"
if not EV_ZIP.exists():
    q = urllib.parse.urlencode({"where": "IP LIKE '191%'", "outFields": "*", "outSR": 4326,
                                "returnGeometry": "true", "f": "geojson"})
    urllib.request.urlretrieve("https://imagery.pasda.psu.edu/ArcGIS/rest/services/pasda/"
                               f"PennDOT/MapServer/30/query?{q}", EV_ZIP)
ez = gpd.read_file(EV_ZIP)
ez = ez[ez.REGISTRATI == "2026"].to_crs(CRS_M)
ez = ez[ez.TOTAL_REG_ > 0]
ez["ev_share"] = (ez.BEV_Q1 + ez.PHEV_Q1) / ez.TOTAL_REG_
ov = gpd.overlay(bg[["GEOID", "geometry"]], ez[["ev_share", "geometry"]], how="intersection",
                 keep_geom_type=True)
ov["a"] = ov.geometry.area
evs = ov.groupby("GEOID").apply(lambda g: np.average(g.ev_share, weights=g.a))
bg["ev_share"] = bg.GEOID.map(evs)
bg["ev_share"] = bg.ev_share.fillna(bg.ev_share.median())
bg["need_ev"] = bg.veh_hh * (1 - bg.garage_share) * bg.ev_share
for c in ["veh_hh", "need", "need_attached", "need_ev"]:
    bg[c] = bg[c].fillna(0)
inc_med = bg.med_income.median()
gar_med = bg.garage_share.median()
lower = (bg.med_income < inc_med).to_numpy()
higher = (bg.med_income >= inc_med).to_numpy()
few = (bg.garage_share < gar_med).to_numpy()

# ---------------------------------------------------------------- catchment matrix
# D[i, j] = walking distance from node j to block group i's centroid node (<= MAX_CUTOFF)
rows, cols, vals = [], [], []
for s in range(0, nb, 40):
    src = bg_node[s:s + 40]
    d = dijkstra(AT, directed=True, indices=src, limit=MAX_CUTOFF)  # dist(node -> bg)
    r, c = np.nonzero(np.isfinite(d))
    rows.append(r + s); cols.append(c); vals.append(d[r, c] + 1.0)   # +1 keeps zeros stored
D = csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(nb, N))
print("catchment matrix nnz:", D.nnz, flush=True)


def catch(cut):
    M = D.copy()
    M.data = (M.data - 1.0 <= cut).astype(np.float64)
    M.eliminate_zeros()
    return M.tocsc()


C = catch(CUTOFF)          # nb x N, 1 if node within 800 m of the block group
CT = C.T.tocsr()           # N x nb

# ---------------------------------------------------------------- stations
st = gpd.read_file(PROCESSED / "stations.geojson").to_crs(CRS_M)
st = st[st.has_l2 & st.in_main_buffer].copy()
st["id"] = st["id"].astype(int)
acc = pd.read_csv(PROCESSED / "station_access.csv")
st = st.merge(acc[["id", "access_category"]], on="id", how="left")
snap, st["node"] = tree.query(np.c_[st.geometry.x, st.geometry.y])
st = st[snap <= 300]
ports_by_node = st.groupby("node").ev_level2_evse_num.sum()
st_nodes = ports_by_node.index.to_numpy()
st_nodes_s1 = np.unique(st.loc[st.access_category == "24/7 unrestricted", "node"])


def covered_by(nodes, M=C):
    if len(nodes) == 0:
        return np.zeros(nb, bool)
    return np.asarray(M[:, nodes].sum(axis=1)).ravel() > 0


cov0 = covered_by(st_nodes)
ports0 = np.asarray(C[:, st_nodes] @ ports_by_node.to_numpy()).ravel()
check = (ports0 - bg.l2_ports_800.to_numpy())
print("check vs l2_ports_800, max abs diff:", np.abs(check).max(), flush=True)

# ---------------------------------------------------------------- A/B: need and 2SFCA
need = bg.need.to_numpy()
pop_j = np.asarray(CT[st_nodes] @ need).ravel()        # need within 800 m of each station node
R = np.where(pop_j > 0, ports_by_node.to_numpy() / np.where(pop_j > 0, pop_j, 1), 0)
a2sfca = np.asarray(C[:, st_nodes] @ R).ravel() * 1000  # ports per 1,000 need households

out = bg[["GEOID", "households", "veh_hh", "need", "need_attached", "ev_share", "need_ev", "garage_share",
          "attached_share", "med_income", "walk_l2_m"]].copy()
out["covered_800"] = cov0
out["covered_800_S1"] = covered_by(st_nodes_s1)
out["covered_400"] = covered_by(st_nodes, catch(400))
out["covered_1200"] = covered_by(st_nodes, catch(1200))
out["ports_800"] = ports0
out["ports_per_1000_need"] = a2sfca
out["income_grp"] = np.where(lower, "Lower income", np.where(higher, "Higher income", None))
out["garage_grp"] = np.where(few, "Few garages", "More garages")
out.to_csv(PROCESSED / "bg_need.csv", index=False)

# ---------------------------------------------------------------- candidates
node_xy = gpd.GeoSeries(gpd.points_from_xy(nx, ny), crs=CRS_M)
in_city = shapely.contains_xy(city, nx, ny)
corr_path = PROCESSED / "commercial_corridors.geojson"
if not corr_path.exists():
    q = urllib.parse.quote("SELECT the_geom, name, corridor_type, comm_count FROM commercial_corridors")
    urllib.request.urlretrieve(f"https://phl.carto.com/api/v2/sql?q={q}&format=GeoJSON", corr_path)
corr = gpd.read_file(corr_path).to_crs(CRS_M)[["name", "corridor_type", "geometry"]]
corr["name"] = corr["name"].str.strip()
nodes_gdf = gpd.GeoDataFrame({"node": np.arange(N)}, geometry=node_xy)
hit = gpd.sjoin(nodes_gdf[in_city], corr.assign(geometry=corr.buffer(CORRIDOR_SNAP_M)),
                predicate="within", how="inner").drop_duplicates("node")
corridor_name = pd.Series(hit["name"].to_numpy(), index=hit.node.to_numpy())
cand_city = np.flatnonzero(in_city)
cand_corr = corridor_name.index.to_numpy()
print(f"candidate nodes: city {len(cand_city)}, corridor {len(cand_corr)}", flush=True)

# ---------------------------------------------------------------- revenue index
# Operator's view: income-weighted vehicle households within 800 m, shared with the
# ports already in reach. A new 2-port site captures 2 / (ports in reach + 2) of a
# block group's weighted demand. Income weight = tract income / citywide median
# (EV purchase rises with income); a version without the weight is a sensitivity.
inc_w = (bg.med_income / inc_med).fillna(1.0).to_numpy()
veh = bg.veh_hh.to_numpy()


def revenue_scores(ports, weight):
    share = PORTS_PER_SITE / (ports + PORTS_PER_SITE)
    return np.asarray(CT @ (veh * weight * share)).ravel()


rev0 = revenue_scores(ports0, inc_w)
rev0_flat = revenue_scores(ports0, np.ones(nb))
ben0 = np.asarray(CT @ (need * ~cov0)).ravel()
cs = pd.DataFrame({"node": cand_corr, "corridor": corridor_name.loc[cand_corr].to_numpy(),
                   "benefit": ben0[cand_corr], "revenue": rev0[cand_corr], "revenue_flat": rev0_flat[cand_corr]})
ll = gpd.GeoSeries(gpd.points_from_xy(nx[cand_corr], ny[cand_corr]), crs=CRS_M).to_crs(4326)
cs["lon"], cs["lat"] = ll.x.to_numpy(), ll.y.to_numpy()
cs.round({"benefit": 1, "revenue": 1, "revenue_flat": 1, "lon": 6, "lat": 6}).to_csv(
    PROCESSED / "candidate_scores.csv", index=False)

# ---------------------------------------------------------------- siting rules
def gap_pp(cov):
    lo = cov[few & lower].mean(); hi = cov[few & higher].mean()
    return (lo - hi) * 100


def record(rule, cov_seq, sites, extra=None):
    """cov_seq: list of coverage vectors after 1..n sites."""
    recs = []
    for n, cov in enumerate(cov_seq, start=1):
        new = cov & ~cov0
        recs.append({"rule": rule, "n_sites": n,
                     "need_new": need[new].sum(),
                     "need_cov_share": need[cov].sum() / need.sum(),
                     "bg_cov_share": cov.mean(),
                     "few_garage_gap_pp": gap_pp(cov),
                     "lower_share_of_new_need": need[new & lower].sum() / max(need[new].sum(), 1e-9)})
    return recs


def greedy_need(cands, weights, cov_start, n_max, M=C, MT=None):
    MT = M.T.tocsr() if MT is None else MT
    cov = cov_start.copy(); picks, seq, gains = [], [], []
    allowed = np.zeros(N, bool); allowed[cands] = True
    for _ in range(n_max):
        gain = np.asarray(MT @ (weights * ~cov)).ravel()
        gain[~allowed] = -1
        j = int(np.argmax(gain)); picks.append(j); gains.append(gain[j])
        cov = cov | (np.asarray(M[:, j].todense()).ravel() > 0)
        seq.append(cov.copy())
    return picks, seq, gains


def greedy_revenue(cands, weight, n_max):
    ports = ports0.copy(); cov = cov0.copy(); picks, seq, gains = [], [], []
    allowed = np.zeros(N, bool); allowed[cands] = True
    for _ in range(n_max):
        sc = revenue_scores(ports, weight); sc[~allowed] = -1
        j = int(np.argmax(sc)); picks.append(j); gains.append(sc[j])
        col = np.asarray(C[:, j].todense()).ravel() > 0
        ports = ports + PORTS_PER_SITE * col; cov = cov | col
        seq.append(cov.copy())
    return picks, seq, gains


def bg_order_rule(order_key):
    """Place each new site at the centroid node of the next uncovered block group in order."""
    cov = cov0.copy(); picks, seq = [], []
    order = np.argsort(order_key, kind="stable")
    k = 0
    while len(picks) < N_MAX and k < len(order):
        i = order[k]; k += 1
        if cov[i]:
            continue
        j = int(bg_node[i]); picks.append(j)
        cov = cov | (np.asarray(C[:, j].todense()).ravel() > 0)
        seq.append(cov.copy())
    return picks, seq


def farthest_first(n_max):
    d_all = dijkstra(A, directed=True, indices=st_nodes, min_only=True)
    dist = d_all[bg_node].copy(); cov = cov0.copy(); picks, seq = [], []
    for _ in range(n_max):
        i = int(np.argmax(dist)); j = int(bg_node[i]); picks.append(j)
        dn = dijkstra(A, directed=True, indices=[j], limit=dist[i])[0][bg_node]
        dist = np.minimum(dist, dn)
        cov = cov | (np.asarray(C[:, j].todense()).ravel() > 0)
        seq.append(cov.copy())
    return picks, seq


curves, sites = [], []


def add_sites(rule, picks, gains=None):
    for r, j in enumerate(picks, start=1):
        sites.append({"rule": rule, "rank": r, "node": j, "x": nx[j], "y": ny[j],
                      "corridor": corridor_name.get(j, None),
                      "gain": None if gains is None else gains[r - 1]})


rules = {}
p, s, gn = greedy_need(cand_city, need, cov0, N_MAX, MT=CT); rules["Need-targeted, any street"] = (p, s, gn)
p, s, gn = greedy_need(cand_corr, need, cov0, N_MAX, MT=CT); rules["Need-targeted, corridors"] = (p, s, gn)
p, s, gn = greedy_revenue(cand_corr, inc_w, N_MAX); rules["Revenue-targeted, corridors"] = (p, s, gn)
p, s = farthest_first(N_MAX); rules["Farthest-first"] = (p, s, None)
inc_key = bg.med_income.fillna(np.inf).to_numpy()
p, s = bg_order_rule(inc_key); rules["Lowest-income-first"] = (p, s, None)
print("rules done", flush=True)
for name, (p, s, gn) in rules.items():
    curves += record(name, s, p); add_sites(name, p, gn)

# random corridor placement: mean and 5th-95th percentile at a grid of n
grid = [10, 25, 50, 75, 100, 150, 200, 300, 400, 500, 600, 700, 800]
for n in grid:
    vals = []
    for _ in range(N_DRAWS // 3):
        cov = cov0 | covered_by(RNG.choice(cand_corr, n, replace=False))
        new = cov & ~cov0
        vals.append((need[new].sum(), need[cov].sum() / need.sum(), cov.mean(), gap_pp(cov),
                     need[new & lower].sum() / max(need[new].sum(), 1e-9)))
    vals = np.array(vals)
    for stat, f in [("mean", np.mean), ("p05", lambda a, axis: np.percentile(a, 5, axis=axis)),
                    ("p95", lambda a, axis: np.percentile(a, 95, axis=axis))]:
        r = f(vals, axis=0)
        curves.append({"rule": f"Random corridor ({stat})", "n_sites": n, "need_new": r[0],
                       "need_cov_share": r[1], "bg_cov_share": r[2], "few_garage_gap_pp": r[3],
                       "lower_share_of_new_need": r[4]})

cur = pd.DataFrame(curves)
cur.to_csv(PROCESSED / "siting_curves.csv", index=False)
sdf = pd.DataFrame(sites)
ll = gpd.GeoSeries(gpd.points_from_xy(sdf.x, sdf.y), crs=CRS_M).to_crs(4326)
sdf["lon"], sdf["lat"] = ll.x, ll.y
sdf["revenue_at_start"] = rev0[sdf.node]
sdf["benefit_at_start"] = ben0[sdf.node]
sdf.drop(columns=["x", "y"]).to_csv(PROCESSED / "siting_sites.csv", index=False)

# walking distance after 100 new sites, per rule
bs = pd.DataFrame({"GEOID": bg.GEOID})
for name, (p, _, _) in rules.items():
    src = np.unique(np.r_[st_nodes, p[:100]])
    bs[name] = dijkstra(A, directed=True, indices=src, min_only=True)[bg_node]
bs["Existing"] = dijkstra(A, directed=True, indices=st_nodes, min_only=True)[bg_node]
bs.to_csv(PROCESSED / "bg_siting.csv", index=False)

# ---------------------------------------------------------------- B: benchmark
K = len(st_nodes)
hh = bg.households.fillna(0).to_numpy()
need_ev = bg.need_ev.to_numpy()
draws = []


def summarize(label, draw, cov):
    return {"placement": label, "draw": draw,
            "need_cov_share": need[cov].sum() / need.sum(),
            "hh_cov_share": hh[cov].sum() / hh.sum(),
            "ev_need_cov_share": need_ev[cov].sum() / need_ev.sum(),
            "need_cov_lower": need[cov & lower].sum() / need[lower].sum(),
            "need_cov_higher": need[cov & higher].sum() / need[higher].sum()}


draws.append(summarize("Existing stations", 0, cov0))
rand_nodes = []
for dr in range(N_DRAWS):
    rn = RNG.choice(cand_city, K, replace=False); rand_nodes.append(rn)
    draws.append(summarize("Random, any street", dr, covered_by(rn)))
    draws.append(summarize("Random, corridors", dr, covered_by(RNG.choice(cand_corr, K, replace=False))))
_, s, _ = greedy_need(cand_city, need, np.zeros(nb, bool), K, MT=CT)
draws.append(summarize("Need-targeted, any street", 0, s[-1]))
_, s, _ = greedy_need(cand_corr, need, np.zeros(nb, bool), K, MT=CT)
draws.append(summarize("Need-targeted, corridors", 0, s[-1]))
pd.DataFrame(draws).assign(n_sites=K).to_csv(PROCESSED / "benchmark_draws.csv", index=False)

# example for the step maps: the random draw closest to the median coverage, and
# coverage after 100 need-targeted corridor sites added to the existing network
rs = np.array([d["need_cov_share"] for d in draws if d["placement"] == "Random, any street"])
ex = int(np.argmin(np.abs(rs - np.median(rs))))
exn = rand_nodes[ex]
exll = gpd.GeoSeries(gpd.points_from_xy(nx[exn], ny[exn]), crs=CRS_M).to_crs(4326)
pd.DataFrame({"draw": ex, "node": exn, "lon": exll.x, "lat": exll.y}).to_csv(
    PROCESSED / "benchmark_example_sites.csv", index=False)
pd.DataFrame({"GEOID": bg.GEOID, "covered_existing": cov0, "covered_random_example": covered_by(exn),
              "covered_need100_corridors": rules["Need-targeted, corridors"][1][99]}).to_csv(
    PROCESSED / "benchmark_example_bg.csv", index=False)
print(f"example random draw {ex}: need covered {rs[ex]:.3f} (median {np.median(rs):.3f})", flush=True)
print("benchmark done, K =", K, flush=True)

# ---------------------------------------------------------------- robustness
# Corridor need-targeted siting (100 sites) chosen under one need definition or
# catchment, evaluated under each definition.
rob = []
need_defs = {"No garage (main)": need, "Attached housing": bg.need_attached.to_numpy(), "All vehicle households": veh,
             "Current EV share, no garage": bg.need_ev.to_numpy()}
RNG_EV = np.random.default_rng(6721)   # separate stream for the EV definition's random reference
for cut in [400, 800, 1200]:
    M = catch(cut); MT = M.T.tocsr()
    c0 = covered_by(st_nodes, M)
    for chosen, w in need_defs.items():
        p, s, _ = greedy_need(cand_corr, w, c0, 100, M=M, MT=MT)
        for evald, w2 in need_defs.items():
            new = s[-1] & ~c0
            rob.append({"catchment_m": cut, "chosen_by": chosen, "evaluated_on": evald,
                        "new_share_of_uncovered": w2[new].sum() / w2[~c0].sum()})
    # random corridor reference for the same catchment
    for evald, w2 in need_defs.items():
        rg = RNG_EV if evald.startswith("Current EV") else RNG
        vals = [w2[(covered_by(rg.choice(cand_corr, 100, replace=False), M) | c0) & ~c0].sum() / w2[~c0].sum()
                for _ in range(100)]
        rob.append({"catchment_m": cut, "chosen_by": "Random corridor (mean)", "evaluated_on": evald,
                    "new_share_of_uncovered": float(np.mean(vals))})
pd.DataFrame(rob).to_csv(PROCESSED / "robustness_need.csv", index=False)
print("done", flush=True)

# ---------------------------------------------------------------- site-screened benchmark
# Rules: analysis/site_benchmark_rules.md (written before computing). Outside-city
# stations stay fixed; only in-city sites are redrawn, from screened candidate pools,
# matching the existing corridor / off-corridor mix. Separate random stream.
RNG_SITE = np.random.default_rng(6722)
CACHE = RAW.parent / "cache"
st_in_nodes = np.unique(st.loc[st.in_city, "node"])
st_out_nodes = np.setdiff1d(st_nodes, st_in_nodes)
corr_set = set(cand_corr.tolist())
ex_corr = np.array([n in corr_set for n in st_in_nodes])
n_corr, n_off = int(ex_corr.sum()), int((~ex_corr).sum())

zon = gpd.read_file(CACHE / "zoning_basedistricts.geojson").to_crs(CRS_M)
zon = zon[zon.zoninggroup.isin(["Commercial/Commercial Mixed-Use", "Industrial/Industrial Mixed-Use",
                                "Special Purpose"])]
zon["geometry"] = zon.geometry.make_valid()
import json as _json
el = _json.loads((CACHE / "osm_parking.json").read_text())["elements"]
pxy = [(e["lon"], e["lat"]) if "lon" in e else (e["center"]["lon"], e["center"]["lat"])
       for e in el if "lon" in e or "center" in e]
park = gpd.GeoDataFrame(geometry=gpd.points_from_xy(*zip(*pxy)), crs=4326).to_crs(CRS_M)
park = park[shapely.contains_xy(city, park.geometry.x.to_numpy(), park.geometry.y.to_numpy())]
park = gpd.sjoin(park, zon[["geometry"]], predicate="within", how="inner").drop_duplicates()
park = park[~park.index.duplicated()]
fac = gpd.read_file(CACHE / "city_facilities.geojson").to_crs(CRS_M)
fac = fac[fac.geometry.notna() & ~fac.geometry.is_empty]
fac["key"] = (fac.site_name.fillna("").str.upper().str.strip() + "|"
              + (fac.geometry.x // 25).astype(int).astype(str) + "|"
              + (fac.geometry.y // 25).astype(int).astype(str))
fac = fac.drop_duplicates("key")
fac = fac[shapely.contains_xy(city, fac.geometry.x.to_numpy(), fac.geometry.y.to_numpy())]
lot_xy = np.r_[np.c_[park.geometry.x.to_numpy(), park.geometry.y.to_numpy()],
               np.c_[fac.geometry.x.to_numpy(), fac.geometry.y.to_numpy()]]
d_lot, n_lot = tree.query(lot_xy)
lot_pool = np.unique(n_lot[d_lot <= 100])
lot_pool = np.setdiff1d(lot_pool, cand_corr)          # no node in both pools
city_in_pool = cand_city
print(f"site benchmark: in-city sites {len(st_in_nodes)} (corridor {n_corr}, off-corridor {n_off}); "
      f"outside sites fixed {len(st_out_nodes)}; pools: corridor {len(cand_corr)}, "
      f"lot/facility {len(lot_pool)} (parking {len(park)}, facilities {len(fac)})", flush=True)

sb = [summarize("Existing stations", 0, cov0)]
for dr in range(N_DRAWS):
    pick = np.r_[RNG_SITE.choice(cand_corr, n_corr, replace=False),
                 RNG_SITE.choice(lot_pool, n_off, replace=False)]
    sb.append(summarize("Random, screened sites", dr, covered_by(np.r_[st_out_nodes, pick])))
    pick = RNG_SITE.choice(city_in_pool, len(st_in_nodes), replace=False)
    sb.append(summarize("Random, city streets (outside fixed)", dr, covered_by(np.r_[st_out_nodes, pick])))
pd.DataFrame(sb).assign(n_in_city=len(st_in_nodes), n_corridor=n_corr, n_off_corridor=n_off,
                        n_outside_fixed=len(st_out_nodes), pool_corridor=len(cand_corr),
                        pool_lot=len(lot_pool)).to_csv(PROCESSED / "benchmark_site_draws.csv", index=False)
print("site benchmark done", flush=True)
