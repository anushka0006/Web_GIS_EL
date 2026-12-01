"""
02_load_postgis.py  -  PHASE 1: load the cleaned layers into PostGIS.

Before running: start the database with   docker compose up -d

For every layer we create TWO tables:
   <layer>        in EPSG:4326 (lat/lon)  -> used by GeoServer, tiles, web map
   <layer>_utm    in EPSG:32643 (metres)  -> used for distance / area queries

Run:   python analysis/02_load_postgis.py
"""

import geopandas as gpd
from sqlalchemy import create_engine, text

from config import *

engine = create_engine(DB_URL)

# Make sure the PostGIS extension is switched on (safe to run many times)
with engine.begin() as con:
    con.execute(text("CREATE EXTENSION IF NOT EXISTS postgis;"))

for layer in ["area", "electoral_wards", "services", "buildings"]:
    gdf = gpd.read_file(GPKG, layer=layer)

    # Call the geometry column "geom" (shorter, common in PostGIS)
    gdf = gdf.rename_geometry("geom")

    # 1) lat/lon copy
    gdf.to_crs(CRS_WGS84).to_postgis(layer, engine, if_exists="replace", index=False)

    # 2) metre copy
    gdf.to_crs(CRS_UTM).to_postgis(f"{layer}_utm", engine, if_exists="replace", index=False)

    print(f"loaded {layer:16s} rows = {len(gdf)}")

# NOTE: we do NOT create spatial indexes here on purpose.
# Q2 asks you to time a query WITHOUT an index first, then WITH one.
# GeoPandas creates an index automatically, so we drop it for buildings_utm
# and services_utm. sql/02_q2_indexes.sql creates it again later.
with engine.begin() as con:
    for t in ["buildings_utm", "services_utm"]:
        con.execute(text(f"DROP INDEX IF EXISTS idx_{t}_geom;"))
print("Done. Check in pgAdmin/QGIS or run:  SELECT count(*) FROM services;")
