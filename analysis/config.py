"""
config.py  -  ONE place for every setting of the project.

All other scripts do `from config import *`, so if you want to change the
ward, the service type or the walking speed, you change it ONLY here.
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# 1. STUDY AREA
# ---------------------------------------------------------------------------
# Pune Municipal Corporation (PMC) has 15 "admin wards" (ward offices).
# The boundaries come from DataMeet (open data, CC BY-SA 2.5 India).
# Write the ward name EXACTLY as it is in the file, e.g.
#   "Admin Ward 03 Kothrud Karveroad", "Admin Ward 08 KasbaVishrambaugwada",
#   "Admin Ward 09 Tilak Road", "Admin Ward 04 Warje Karvenagar"
WARD_NAME = "Admin Ward 03 Kothrud Karveroad"

# Short name used for files and the database (no spaces).
AREA_SLUG = "kothrud"

# DataMeet files (downloaded automatically by 01_get_data.py)
ADMIN_WARDS_URL = ("https://raw.githubusercontent.com/datameet/Municipal_Spatial_Data/"
                   "master/Pune/pune-admin-wards_2017.geojson")
# Smaller "electoral wards" (prabhags). We use them in Q7 as the "ward" unit.
ELECTORAL_WARDS_URL = ("https://raw.githubusercontent.com/datameet/Municipal_Spatial_Data/"
                       "master/Pune/pune-electoral-wards_2017.geojson")

# Extra margin around the ward when we download the street network,
# so that people near the edge can still walk to a clinic just outside.
MARGIN_M = 2000

# ---------------------------------------------------------------------------
# 2. SERVICE TYPE  (our target users are senior citizens, 60+ years)
# ---------------------------------------------------------------------------
# Healthcare = hospitals, clinics, doctors and anything tagged healthcare=*
# (These are the tags given in the assignment table.)
# NOTE: use the SAME service type as your earlier nearby-services project.
SERVICE_TAGS = {
    "amenity": ["hospital", "clinic", "doctors"],
    "healthcare": True,          # True = any value of healthcare=*
}
SERVICE_LABEL = "healthcare"

# Columns we keep from OpenStreetMap after cleaning
KEEP_COLUMNS = ["osmid", "name", "amenity", "healthcare",
                "phone", "opening_hours", "addr:street"]

# ---------------------------------------------------------------------------
# 3. COORDINATE SYSTEMS
# ---------------------------------------------------------------------------
# Pune is at about 73.85 E.  UTM zone = floor((73.85 + 180) / 6) + 1 = 43
# Northern hemisphere -> EPSG:32643 (WGS 84 / UTM zone 43N). Unit = metre.
CRS_WGS84 = "EPSG:4326"      # latitude / longitude (degrees) - for storage & web
CRS_UTM = "EPSG:32643"       # metres - for distance and area work
CRS_WEB = "EPSG:3857"        # Web Mercator - only used to compare areas in Q1

# ---------------------------------------------------------------------------
# 4. WALKING ASSUMPTIONS
# ---------------------------------------------------------------------------
WALK_MINUTES = 15            # urban area -> 15 minutes (assignment rule)
SPEED_NORMAL_KMH = 4.8       # normal adult walking speed
SPEED_SENIOR_KMH = 3.6       # common assumption for elderly walkers (Q8)

# distance (metres) = speed (km/h) * 1000 / 60 * minutes
THRESHOLD_NORMAL_M = SPEED_NORMAL_KMH * 1000 / 60 * WALK_MINUTES   # 1200 m
THRESHOLD_SENIOR_M = SPEED_SENIOR_KMH * 1000 / 60 * WALK_MINUTES   # 900 m

# H3 hexagon resolutions (8 = ~0.74 km2 per cell, 9 = ~0.11 km2 per cell)
H3_RESOLUTIONS = [8, 9]

# ---------------------------------------------------------------------------
# 5. FOLDERS
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent      # the repo folder
DATA = ROOT / "data"                               # NOT committed to git
RAW = DATA / "raw"
OUT = DATA / "processed"
GPKG = OUT / f"{AREA_SLUG}.gpkg"                   # one GeoPackage, many layers
WEB_DATA = ROOT / "client" / "data"                # small GeoJSON for the website

# WorldPop 100 m population raster (download by hand, see GUIDE.md step 4)
WORLDPOP_TIF = RAW / "ind_ppp_2020_constrained.tif"

# Copernicus 30 m DEM tile covering 18-19 N, 73-74 E (no login needed)
DEM_URL = ("https://copernicus-dem-30m.s3.amazonaws.com/"
           "Copernicus_DSM_COG_10_N18_00_E073_00_DEM/"
           "Copernicus_DSM_COG_10_N18_00_E073_00_DEM.tif")
DEM_CLIP = DATA / "dem" / "dem_clip.tif"

for folder in [RAW, OUT, WEB_DATA, DEM_CLIP.parent]:
    folder.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# 6. DATABASE  (PostGIS running in Docker, see docker-compose.yml)
# ---------------------------------------------------------------------------
# Values are read from the .env file if it exists, otherwise defaults are used.
import os
try:
    from dotenv import load_dotenv          # optional helper package
    load_dotenv(ROOT / ".env")
except ImportError:
    pass

DB_USER = os.getenv("POSTGRES_USER", "gis")
DB_PASS = os.getenv("POSTGRES_PASSWORD", "change_me")
DB_NAME = os.getenv("POSTGRES_DB", "webgis")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_URL = f"postgresql+psycopg://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
