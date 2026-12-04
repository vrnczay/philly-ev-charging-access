"""
Step 8: block group covariates for the station location model
(specification: analysis/station_model_rules.md, written before fitting).

For each analysis block group:
  - stations_in, l2_ports_in: public Level 2 stations and ports located inside it
  - renter_share (ACS B25044)
  - zoned_comm_share, zoned_ind_share: share of land in commercial / industrial
    zoning groups (City zoning base districts)
  - corridor: intersects a City commercial corridor polygon
  - city_sites: distinct City facility sites (City Facilities layer)
  - jobs: LEHD LODES 8 workplace jobs, 2022, all jobs
  - parking: OpenStreetMap amenity=parking features
  - dist_substation_m: centroid to nearest OpenStreetMap power=substation

Downloads are cached in data/cache/ (not committed).
Output: data/processed/bg_feasibility.csv
"""
import gzip
import io
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import geopandas as gpd
import requests
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))
from config import PROCESSED, CACHE, CRS_M, CRS_LL, ACS_YEAR, STATE_FIPS, COUNTY_FIPS, census_key

UA = {"User-Agent": "philly-ev-charging-access course project"}


def cached(name, fetch):
    p = CACHE / name
    if not p.exists():
        print("downloading", name, flush=True)
        p.write_bytes(fetch())
    return p


# ---------------------------------------------------------------- block groups
bga = gpd.read_file(PROCESSED / "bg_access.geojson").to_crs(CRS_M)
bg = bga[bga.in_universe].reset_index(drop=True)[["GEOID", "tract_geoid", "ALAND", "geometry"]]
bg["area_m2"] = bg.geometry.area
cent = bg.geometry.centroid

# ---------------------------------------------------------------- stations inside each block group
st = gpd.read_file(PROCESSED / "stations.geojson").to_crs(CRS_M)
st = st[st.has_l2 & st.in_city]
j = gpd.sjoin(st[["id", "ev_level2_evse_num", "geometry"]], bg[["GEOID", "geometry"]],
              predicate="within", how="inner")
cnt = j.groupby("GEOID").agg(stations_in=("id", "size"), l2_ports_in=("ev_level2_evse_num", "sum"))
print(f"L2 stations in city: {len(st)}; inside analysis block groups: {len(j)}")

# ---------------------------------------------------------------- ACS renter share (B25044)
def fetch_acs():
    r = requests.get(f"https://api.census.gov/data/{ACS_YEAR}/acs/acs5",
                     params={"get": "B25044_001E,B25044_009E", "for": "block group:*",
                             "in": f"state:{STATE_FIPS} county:{COUNTY_FIPS}", "key": census_key()},
                     timeout=60)
    r.raise_for_status()
    return r.content


acs = json.loads(cached(f"acs{ACS_YEAR}_b25044_bg.json", fetch_acs).read_text())
acs = pd.DataFrame(acs[1:], columns=acs[0])
acs["GEOID"] = acs.state + acs.county + acs.tract + acs["block group"]
tot = pd.to_numeric(acs.B25044_001E); rent = pd.to_numeric(acs.B25044_009E)
acs["renter_share"] = np.where(tot > 0, rent / tot.where(tot > 0, 1), np.nan)
acs = acs.set_index("GEOID")[["renter_share"]]

# ---------------------------------------------------------------- zoning base districts
CARTO = "https://phl.carto.com/api/v2/sql"
zp = cached("zoning_basedistricts.geojson", lambda: requests.get(
    CARTO, params={"q": "SELECT zoninggroup, the_geom FROM zoning_basedistricts",
                   "format": "GeoJSON"}, headers=UA, timeout=300).content)
zon = gpd.read_file(zp).to_crs(CRS_M)
zon["geometry"] = zon.geometry.make_valid()
zon = zon.explode(index_parts=False)
zon = zon[zon.geom_type.isin(["Polygon", "MultiPolygon"])]
ov = gpd.overlay(bg[["GEOID", "geometry"]], zon[["zoninggroup", "geometry"]],
                 how="intersection", keep_geom_type=True)
ov["a"] = ov.geometry.area
za = ov.pivot_table(index="GEOID", columns="zoninggroup", values="a", aggfunc="sum", fill_value=0)
zoned = za.sum(axis=1)
zshare = pd.DataFrame({
    "zoned_comm_share": za.get("Commercial/Commercial Mixed-Use", 0) / zoned,
    "zoned_ind_share": za.get("Industrial/Industrial Mixed-Use", 0) / zoned,
})

# ---------------------------------------------------------------- commercial corridors
corr = gpd.read_file(PROCESSED / "commercial_corridors.geojson").to_crs(CRS_M)
hit = gpd.sjoin(bg[["GEOID", "geometry"]], corr[["geometry"]], predicate="intersects", how="inner")
corridor = pd.Series(1, index=hit.GEOID.unique(), name="corridor")

# ---------------------------------------------------------------- City facilities
FAC = ("https://services.arcgis.com/fLeGjb7u4uXqeF9q/arcgis/rest/services/"
       "City_Facilities_pub/FeatureServer/0/query")


def fetch_fac():
    feats, off = [], 0
    while True:
        r = requests.get(FAC, params={"where": "1=1", "outFields": "site_name,asset_name",
                                      "outSR": 4326, "f": "geojson", "resultOffset": off,
                                      "resultRecordCount": 1000}, headers=UA, timeout=120)
        r.raise_for_status()
        f = r.json()["features"]
        feats += f
        if len(f) < 1000:
            break
        off += 1000
    return json.dumps({"type": "FeatureCollection", "features": feats}).encode()


fac = gpd.read_file(cached("city_facilities.geojson", fetch_fac)).to_crs(CRS_M)
fac = fac[fac.geometry.notna() & ~fac.geometry.is_empty]
# distinct sites: one per site name and location (several assets can share a site)
fac["key"] = (fac.site_name.fillna("").str.upper().str.strip() + "|"
              + (fac.geometry.x // 25).astype(int).astype(str) + "|"
              + (fac.geometry.y // 25).astype(int).astype(str))
fac = fac.drop_duplicates("key")
fj = gpd.sjoin(fac[["geometry"]], bg[["GEOID", "geometry"]], predicate="within", how="inner")
city_sites = fj.groupby("GEOID").size().rename("city_sites")
print(f"City facility records -> distinct sites: {len(fac)}")

# ---------------------------------------------------------------- LODES jobs
LODES = "https://lehd.ces.census.gov/data/lodes/LODES8/pa/wac/pa_wac_S000_JT00_2022.csv.gz"
lp = cached("pa_wac_S000_JT00_2022.csv.gz", lambda: requests.get(LODES, headers=UA, timeout=300).content)
with gzip.open(lp) as fh:
    wac = pd.read_csv(fh, usecols=["w_geocode", "C000"], dtype={"w_geocode": str})
wac = wac[wac.w_geocode.str[:5] == STATE_FIPS + COUNTY_FIPS]
jobs = wac.groupby(wac.w_geocode.str[:12]).C000.sum().rename("jobs")

# ---------------------------------------------------------------- OpenStreetMap parking and substations
OVERPASS = "https://overpass-api.de/api/interpreter"
bbox = bga.to_crs(CRS_LL).total_bounds  # minx, miny, maxx, maxy
bb = f"{bbox[1]:.4f},{bbox[0]:.4f},{bbox[3]:.4f},{bbox[2]:.4f}"


def overpass(tag):
    def f():
        q = f'[out:json][timeout:180];nwr[{tag}]({bb});out center;'
        for attempt in range(4):
            r = requests.post(OVERPASS, data={"data": q}, headers=UA, timeout=240)
            if r.status_code == 200:
                return r.content
            time.sleep(20)
        r.raise_for_status()
    return f


def osm_points(name, tag):
    el = json.loads(cached(name, overpass(tag)).read_text())["elements"]
    xy = [(e["lon"], e["lat"]) if "lon" in e else (e["center"]["lon"], e["center"]["lat"])
          for e in el if "lon" in e or "center" in e]
    return gpd.GeoDataFrame(geometry=gpd.points_from_xy(*zip(*xy)), crs=CRS_LL).to_crs(CRS_M)


park = osm_points("osm_parking.json", '"amenity"="parking"')
pj = gpd.sjoin(park, bg[["GEOID", "geometry"]], predicate="within", how="inner")
parking = pj.groupby("GEOID").size().rename("parking")

subs = osm_points("osm_substations.json", '"power"="substation"')
d_sub, _ = cKDTree(np.c_[subs.geometry.x, subs.geometry.y]).query(np.c_[cent.x, cent.y])
print(f"OSM parking features: {len(park)}; substations: {len(subs)}")

# ---------------------------------------------------------------- assemble
out = bg[["GEOID", "tract_geoid", "ALAND", "area_m2"]].set_index("GEOID")
out = out.join(cnt).join(acs).join(zshare).join(corridor).join(city_sites).join(jobs).join(parking)
for c in ["stations_in", "l2_ports_in", "corridor", "city_sites", "jobs", "parking"]:
    out[c] = out[c].fillna(0).astype(int)
for c in ["zoned_comm_share", "zoned_ind_share"]:
    out[c] = out[c].fillna(0)
out["dist_substation_m"] = d_sub
out = out.reset_index()
out.to_csv(PROCESSED / "bg_feasibility.csv", index=False)
print(out.describe().T.round(3).to_string())
