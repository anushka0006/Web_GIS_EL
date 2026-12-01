"""
05_dem_clip.py  -  PHASE 2: get an elevation (DEM) raster for GeoServer.

We use the Copernicus DEM GLO-30 (30 m, free, no login, hosted on AWS).
It is a very close cousin of SRTM 30 m. If your teacher wants SRTM exactly,
download the SRTM tile from NASA Earthdata (needs a free login) and put it
in data/raw/ - then change the INPUT line below.

The tile covers 1 x 1 degree (very big), so we CLIP it to our ward + 2 km.

Run:   python analysis/05_dem_clip.py
"""

import geopandas as gpd
import rasterio
from rasterio.mask import mask

from config import *

area = gpd.read_file(GPKG, layer="area")
clip_shape = area.to_crs(CRS_UTM).buffer(MARGIN_M).to_crs(CRS_WGS84)

# "/vsicurl/" lets GDAL read only the needed part of the file over the internet
INPUT = "/vsicurl/" + DEM_URL

with rasterio.open(INPUT) as src:
    clipped, transform = mask(src, clip_shape.geometry, crop=True, nodata=-9999)
    profile = src.profile.copy()

profile.update(driver="GTiff", height=clipped.shape[1], width=clipped.shape[2],
               transform=transform, nodata=-9999, compress="deflate", tiled=False)
profile.pop("blockxsize", None); profile.pop("blockysize", None)

with rasterio.open(DEM_CLIP, "w", **profile) as dst:
    dst.write(clipped)

valid = clipped[clipped > -9999]
print("saved", DEM_CLIP, "| size", clipped.shape[1:], "| elevation",
      int(valid.min()), "to", int(valid.max()), "m")
