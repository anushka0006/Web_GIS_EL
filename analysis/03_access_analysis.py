"""
03_access_analysis.py  -  PHASE 3: who cannot walk to a clinic in 15 minutes?

What this script does, in simple words:
  1. Loads the walking network and the healthcare places.
  2. For EVERY street corner (node) it finds the walking distance to the
     nearest healthcare place (one "multi-source Dijkstra" run).
  3. Makes a 15-minute walking ISOCHRONE around every clinic, and a simple
     straight-line BUFFER of the same distance, for comparison.
  4. Gets population (WorldPop 100 m raster; if missing -> building area proxy).
  5. Covers the ward with H3 hexagons (resolution 8 and 9) and computes,
     for each hexagon centre, the walking distance to the nearest clinic.
  6. Prints the coverage numbers for Q7 and Q8 (normal 4.8 km/h vs senior 3.6 km/h).
  7. Saves results to the GeoPackage, to PostGIS (if running) and to GeoJSON
     for the website.

Run:   python analysis/03_access_analysis.py
"""

import geopandas as gpd
import h3
import networkx as nx
import numpy as np
import osmnx as ox
import pandas as pd
from shapely.geometry import Point, Polygon

from config import *

# ---------------------------------------------------------------------------
# STEP 1: load data
# ---------------------------------------------------------------------------
print("1) Loading data ...")
area = gpd.read_file(GPKG, layer="area")
services = gpd.read_file(GPKG, layer="services")
buildings = gpd.read_file(GPKG, layer="buildings")
wards = gpd.read_file(GPKG, layer="electoral_wards")

G = ox.load_graphml(OUT / f"{AREA_SLUG}_walk.graphml")
G = ox.project_graph(G, to_crs=CRS_UTM)     # metres, so edge "length" = metres
G = ox.convert.to_undirected(G)             # walking works in both directions

area_utm = area.to_crs(CRS_UTM)
area_poly_utm = area_utm.geometry.iloc[0]
services_utm = services.to_crs(CRS_UTM)

# Snap every clinic to its nearest street node
services_utm["node"] = ox.distance.nearest_nodes(
    G, services_utm.geometry.x, services_utm.geometry.y)

# ---------------------------------------------------------------------------
# STEP 2: distance from every node to the nearest clinic
# ---------------------------------------------------------------------------
# Multi-source Dijkstra = start from ALL clinics at the same time.
# Result: {node_id: metres to the closest clinic}
print("2) Network distance from every node to the nearest clinic ...")
dist_to_nearest = nx.multi_source_dijkstra_path_length(
    G, sources=set(services_utm["node"]), weight="length")

nodes = ox.convert.graph_to_gdfs(G, edges=False)   # node points in UTM
nodes["dist_m"] = nodes.index.map(dist_to_nearest).astype(float)  # NaN = unreachable


def network_distance(points_utm):
    """Walking distance (m) to the nearest clinic for a list of UTM points.
    Each point is snapped to its nearest street node, then we look up that
    node's distance and add the short straight walk to reach the street."""
    xs, ys = points_utm.x.values, points_utm.y.values
    node_ids, snap = ox.distance.nearest_nodes(G, xs, ys, return_dist=True)
    return nodes.loc[node_ids, "dist_m"].values + np.array(snap)


# ---------------------------------------------------------------------------
# STEP 3: isochrones and buffers
# ---------------------------------------------------------------------------
print("3) Building isochrones (network) and buffers (straight line) ...")
edges = ox.convert.graph_to_gdfs(G, nodes=False).reset_index()

iso_rows = []
for _, row in services_utm.iterrows():
    # all nodes we can reach from this clinic within 1200 m of walking
    reached = nx.single_source_dijkstra_path_length(
        G, row["node"], cutoff=THRESHOLD_NORMAL_M, weight="length")
    reached = set(reached)
    # keep the street segments whose both ends were reached
    sub = edges[edges["u"].isin(reached) & edges["v"].isin(reached)]
    # thicken the streets by 40 m and merge them -> isochrone polygon
    poly = sub.buffer(40).union_all() if len(sub) else row.geometry.buffer(40)
    iso_rows.append({"sid": row["sid"], "name": row["name"], "geometry": poly})

isochrones = gpd.GeoDataFrame(iso_rows, crs=CRS_UTM)
buffers = services_utm[["sid", "name"]].copy()
buffers["geometry"] = services_utm.buffer(THRESHOLD_NORMAL_M)
buffers = gpd.GeoDataFrame(buffers, geometry="geometry", crs=CRS_UTM)

iso_union = isochrones.union_all().intersection(area_poly_utm)
buf_union = buffers.union_all().intersection(area_poly_utm)
print(f"   area covered by isochrones: {iso_union.area / area_poly_utm.area:.1%}")
print(f"   area covered by buffers   : {buf_union.area / area_poly_utm.area:.1%}")

# ---------------------------------------------------------------------------
# STEP 4: population points
# ---------------------------------------------------------------------------
print("4) Population ...")
if WORLDPOP_TIF.exists():
    import rasterio
    from rasterio.windows import from_bounds

    POP_SOURCE = "WorldPop 2020 constrained, 100 m"
    minx, miny, maxx, maxy = area.total_bounds
    with rasterio.open(WORLDPOP_TIF) as src:
        win = from_bounds(minx, miny, maxx, maxy, src.transform)
        arr = src.read(1, window=win)
        tr = src.window_transform(win)
    rows, cols = np.where(arr > 0)                      # pixels with people
    xs, ys = rasterio.transform.xy(tr, rows, cols)      # pixel centres (lon/lat)
    pop = gpd.GeoDataFrame({"pop": arr[rows, cols]},
                           geometry=gpd.points_from_xy(xs, ys), crs=CRS_WGS84)
else:
    # Proxy: more building floor area = more people.
    POP_SOURCE = "PROXY: building footprint area (WorldPop file not found)"
    b = buildings.to_crs(CRS_UTM)
    pop = gpd.GeoDataFrame({"pop": b.area.values},
                           geometry=b.centroid.to_crs(CRS_WGS84).values, crs=CRS_WGS84)

pop = pop[pop.within(area.geometry.iloc[0])].reset_index(drop=True)
pop_utm = pop.to_crs(CRS_UTM)
print("   source:", POP_SOURCE, "| points:", len(pop), "| total:", round(pop["pop"].sum()))

# Walking distance for every population point (the finest level we have)
pop["dist_m"] = network_distance(pop_utm.geometry)
pop["in_buffer"] = pop_utm.within(buf_union)

# ---------------------------------------------------------------------------
# STEP 5: H3 hexagons
# ---------------------------------------------------------------------------
print("5) H3 hexagons ...")
area_geom = area.geometry.iloc[0]
hex_layers = {}
for res in H3_RESOLUTIONS:
    cells = h3.geo_to_cells(area_geom, res)          # cells whose centre is in the ward
    recs = []
    for c in cells:
        lat, lng = h3.cell_to_latlng(c)
        boundary = [(x, y) for (y, x) in h3.cell_to_boundary(c)]   # (lat,lng) -> (x,y)
        recs.append({"h3": c, "geometry": Polygon(boundary), "lon": lng, "lat": lat})
    hx = gpd.GeoDataFrame(recs, crs=CRS_WGS84)

    # population of each cell = sum of the population points that fall in it
    pop["h3"] = [h3.latlng_to_cell(p.y, p.x, res) for p in pop.geometry]
    hx["pop"] = hx["h3"].map(pop.groupby("h3")["pop"].sum()).fillna(0).round(1)

    # distance from the CELL CENTRE to the nearest clinic
    centres = gpd.GeoSeries(gpd.points_from_xy(hx["lon"], hx["lat"]), crs=CRS_WGS84).to_crs(CRS_UTM)
    hx["dist_m"] = network_distance(centres).round(0)

    # walking minutes for a normal adult and for a senior
    hx["min_normal"] = (hx["dist_m"] / (SPEED_NORMAL_KMH * 1000 / 60)).round(1)
    hx["min_senior"] = (hx["dist_m"] / (SPEED_SENIOR_KMH * 1000 / 60)).round(1)
    hx["ok_normal"] = hx["dist_m"] <= THRESHOLD_NORMAL_M
    hx["ok_senior"] = hx["dist_m"] <= THRESHOLD_SENIOR_M
    hx["res"] = res
    # tells the web page whether "pop" is real people or building m2 (proxy)
    hx["pop_source"] = "worldpop" if WORLDPOP_TIF.exists() else "proxy"
    hex_layers[res] = hx.drop(columns=["lon", "lat"])

# ---------------------------------------------------------------------------
# STEP 6: coverage numbers (Q7, Q8)
# ---------------------------------------------------------------------------
def share_beyond(pop_values, dist_values, limit):
    """% of population whose distance is more than the limit."""
    pop_values, dist_values = np.asarray(pop_values), np.asarray(dist_values)
    far = np.nan_to_num(dist_values, nan=1e9) > limit
    return 100 * pop_values[far].sum() / pop_values.sum()


# Ward level: whole ward gets the distance measured at its centre point (MAUP!)
w_utm = wards.to_crs(CRS_UTM)
wards["dist_m"] = network_distance(w_utm.representative_point())
wards["pop"] = [pop[pop.within(g)]["pop"].sum() for g in wards.geometry]

print("\n================  RESULTS (copy into ANSWERS.md)  ================")
print("Population source:", POP_SOURCE)
print("Total population in area:", round(pop["pop"].sum()))
print("\nQ7  share of population BEYOND 15 min (1200 m) at 4.8 km/h")
print(f"   by straight-line buffer      : {100 - 100 * pop[pop.in_buffer]['pop'].sum() / pop['pop'].sum():5.1f} %")
print(f"   by network (population points): {share_beyond(pop['pop'], pop['dist_m'], THRESHOLD_NORMAL_M):5.1f} %")
print(f"   by network, electoral wards  : {share_beyond(wards['pop'], wards['dist_m'], THRESHOLD_NORMAL_M):5.1f} %")
for res, hx in hex_layers.items():
    print(f"   by network, H3 resolution {res}  : {share_beyond(hx['pop'], hx['dist_m'], THRESHOLD_NORMAL_M):5.1f} %")

worst = hex_layers[9][hex_layers[9]["pop"] > 0].sort_values("dist_m", ascending=False).iloc[0]
print(f"   worst-served populated H3 res-9 cell: {worst['h3']}  ({worst['dist_m']:.0f} m, pop {worst['pop']})")

print("\nQ8  senior walking speed 3.6 km/h -> 15 min = 900 m (population points)")
a = share_beyond(pop["pop"], pop["dist_m"], THRESHOLD_NORMAL_M)
b = share_beyond(pop["pop"], pop["dist_m"], THRESHOLD_SENIOR_M)
print(f"   coverage at 4.8 km/h : {100 - a:5.1f} %")
print(f"   coverage at 3.6 km/h : {100 - b:5.1f} %")
print(f"   percentage points lost for seniors: {b - a:5.1f}")
lost = hex_layers[9][hex_layers[9]["ok_normal"] & ~hex_layers[9]["ok_senior"]]
print(f"   res-9 cells that are OK for adults but NOT for seniors: {len(lost)} (pop {lost['pop'].sum():.0f})")
print("   (open layer 'hex_r9' in QGIS, filter ok_normal=1 AND ok_senior=0 to see WHERE)")
print("==================================================================\n")

# ---------------------------------------------------------------------------
# STEP 7: save results
# ---------------------------------------------------------------------------
print("7) Saving ...")
isochrones.to_crs(CRS_WGS84).to_file(GPKG, layer="isochrones", driver="GPKG")
buffers.to_crs(CRS_WGS84).to_file(GPKG, layer="buffers", driver="GPKG")
wards.to_file(GPKG, layer="electoral_wards_access", driver="GPKG")
for res, hx in hex_layers.items():
    hx.to_file(GPKG, layer=f"hex_r{res}", driver="GPKG")

# small GeoJSON files for the public website (Phase 5)
hex_layers[9].to_file(WEB_DATA / "hex_r9.geojson", driver="GeoJSON")
services[["sid", "name", "type", "phone", "opening_hours", "in_area", "geometry"]].to_file(
    WEB_DATA / "services.geojson", driver="GeoJSON")
area.to_file(WEB_DATA / "area.geojson", driver="GeoJSON")

# write to PostGIS if the database is running (needed for pg_tileserv)
try:
    from sqlalchemy import create_engine
    engine = create_engine(DB_URL)
    for res, hx in hex_layers.items():
        hx.rename_geometry("geom").to_postgis(f"hex_r{res}", engine, if_exists="replace", index=False)
    isochrones.rename_geometry("geom").to_crs(CRS_WGS84).to_postgis("isochrones", engine, if_exists="replace", index=False)
    buffers.rename_geometry("geom").to_crs(CRS_WGS84).to_postgis("buffers", engine, if_exists="replace", index=False)
    print("   written to PostGIS: hex_r8, hex_r9, isochrones, buffers")
except Exception as e:
    print("   PostGIS not reachable, skipped (start it with docker compose up -d):", type(e).__name__)
print("Done!")
