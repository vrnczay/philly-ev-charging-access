"""
Step 6: geography covariates for the adjusted income-gap analysis.

  dist_cityhall_m   straight-line distance from block group centroid to City Hall
  res_density       housing units per square kilometer of land
  dist_major_road_m straight-line distance from centroid to the nearest
                    motorway, trunk, or primary road (OSM drive network)

Output: data/processed/bg_covariates.csv
"""
import sys
from pathlib import Path

import geopandas as gpd
import osmnx as ox
from shapely.geometry import Point

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))
from config import RAW, PROCESSED, CRS_M

bg = gpd.read_file(PROCESSED / "blockgroups.geojson").to_crs(CRS_M)
cent = bg.geometry.centroid

city_hall = gpd.GeoSeries([Point(-75.1636, 39.9524)], crs=4326).to_crs(CRS_M).iloc[0]
bg["dist_cityhall_m"] = cent.distance(city_hall)
bg["res_density"] = bg.housing_units / (bg.ALAND.astype(float) / 1e6)

G = ox.load_graphml(RAW / "drive_buffered.graphml")
edges = ox.graph_to_gdfs(G, nodes=False).to_crs(CRS_M)
hw = edges["highway"].astype(str)
major = edges[hw.str.contains("motorway|trunk|primary")]
major_union = major.geometry.unary_union
bg["dist_major_road_m"] = cent.distance(major_union)
print(f"major road edges: {len(major)}")

bg[["GEOID", "dist_cityhall_m", "res_density", "dist_major_road_m"]].to_csv(
    PROCESSED / "bg_covariates.csv", index=False)
print(bg[["dist_cityhall_m", "res_density", "dist_major_road_m"]].describe().round(0))
