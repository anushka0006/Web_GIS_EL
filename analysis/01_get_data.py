"""
01_get_data.py  -  PHASE 1: download and clean the data.

What this script does, in simple words:
  1. Downloads the Pune ward boundaries (DataMeet) and picks our ward.
  2. Downloads from OpenStreetMap (through OSMnx):
        - the healthcare places  (our "service")
        - the building footprints
        - the walking street network  (ward + 2 km margin)
  3. Cleans the healthcare places: polygons -> points, removes duplicates,
     keeps only useful columns.
  4. Saves everything into ONE GeoPackage file: data/processed/<area>.gpkg

Run:   python analysis/01_get_data.py
"""

import geopandas as gpd
import osmnx as ox
import pandas as pd

from config import *

ox.settings.use_cache = True        # re-running does not download again
ox.settings.log_console = True      # print progress messages
ox.settings.requests_timeout = 300  # Overpass can be slow, wait up to 5 min

# ---------------------------------------------------------------------------
# STEP 1: study area polygon
# ---------------------------------------------------------------------------
print("1) Reading ward boundaries from DataMeet ...")
wards = gpd.read_file(ADMIN_WARDS_URL).to_crs(CRS_WGS84)
area = wards[wards["name"] == WARD_NAME].copy()
if area.empty:
    raise SystemExit(f"Ward '{WARD_NAME}' not found. Choose one of:\n{wards['name'].tolist()}")
area = area[["name", "geometry"]]
print("   Study area:", WARD_NAME)

# Electoral wards (prabhags) that lie inside our admin ward - used in Q7.
ew = gpd.read_file(ELECTORAL_WARDS_URL).to_crs(CRS_WGS84)
ew = ew[ew.representative_point().within(area.geometry.iloc[0])].copy()
ew = ew.reset_index(drop=True)
ew["ward_id"] = ew.index + 1
print("   Electoral wards inside the area:", len(ew))

# Area + 2 km margin (buffer must be done in metres -> use UTM, then go back)
area_utm = area.to_crs(CRS_UTM)
margin_poly = area_utm.buffer(MARGIN_M).to_crs(CRS_WGS84).geometry.iloc[0]

# ---------------------------------------------------------------------------
# STEP 2: download from OpenStreetMap
# ---------------------------------------------------------------------------
print("2) Downloading healthcare places from OSM ...")
# We download in the margin too, because a clinic just outside the ward
# is still a valid "nearest clinic" for people living near the border.
services_raw = ox.features_from_polygon(margin_poly, tags=SERVICE_TAGS)
print("   raw features:", len(services_raw))

print("   Downloading building footprints ...")
buildings = ox.features_from_polygon(margin_poly, tags={"building": True})
buildings = buildings[buildings.geom_type.isin(["Polygon", "MultiPolygon"])]
# OSMnx 2.x puts (element, id) in the index -> make them normal columns
buildings = buildings.reset_index().rename(columns={"id": "osmid"})
buildings = buildings[["osmid", "building", "geometry"]]
print("   buildings:", len(buildings))

print("   Downloading the walking network ...")
G = ox.graph_from_polygon(margin_poly, network_type="walk")
print("   network nodes:", len(G.nodes), " edges:", len(G.edges))
ox.save_graphml(G, OUT / f"{AREA_SLUG}_walk.graphml")

# ---------------------------------------------------------------------------
# STEP 3: clean the services
# ---------------------------------------------------------------------------
print("3) Cleaning services ...")
s = services_raw.reset_index()            # element + id become normal columns
s = s.rename(columns={"id": "osmid"})

# a) polygons (hospital buildings) -> one point inside the polygon
s["geometry"] = s.geometry.representative_point()

# b) keep only useful columns (some may not exist in every area)
cols = [c for c in KEEP_COLUMNS if c in s.columns]
s = s[cols + ["geometry"]].copy()
s = s.rename(columns={"addr:street": "street"})

# c) one simple "type" column: amenity if present, else healthcare value
s["type"] = s["amenity"].fillna(s.get("healthcare"))
s["type"] = s["type"].fillna("healthcare")

# d) remove duplicates
#    - the same clinic mapped as a point AND a building -> same name + very close
#    - we round coordinates in metres (UTM) to 10 m and drop repeats
s_utm = s.to_crs(CRS_UTM)
s["key"] = (s["name"].fillna("noname").str.lower().str.strip() + "_"
            + (s_utm.geometry.x // 10).astype(int).astype(str) + "_"
            + (s_utm.geometry.y // 10).astype(int).astype(str))
before = len(s)
s = s.drop_duplicates("key").drop(columns="key")
print(f"   removed {before - len(s)} duplicates")

# e) flag which services are inside the ward (the rest are in the margin)
s["in_area"] = s.within(area.geometry.iloc[0])
s = s.reset_index(drop=True)
s["sid"] = s.index + 1                    # simple service id 1, 2, 3 ...
print("   services in margin+area:", len(s), "| inside area:", int(s["in_area"].sum()))

# ---------------------------------------------------------------------------
# STEP 4: save to one GeoPackage
# ---------------------------------------------------------------------------
print("4) Saving to", GPKG)
area.to_file(GPKG, layer="area", driver="GPKG")
ew.to_file(GPKG, layer="electoral_wards", driver="GPKG")
s.to_file(GPKG, layer="services", driver="GPKG")
buildings.to_file(GPKG, layer="buildings", driver="GPKG")
print("Done! Open the .gpkg in QGIS to check the layers.")
