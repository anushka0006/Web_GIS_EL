"""
04_q6_straight_vs_network.py  -  Q6: was the "straight-line nearest" right?

For 30 random points inside the ward we find the nearest clinic in two ways:
   A) straight line ("as the crow flies")  - what the earlier project did
   B) real walking distance on the streets
Then we count how often the answer is a DIFFERENT clinic and how much longer
the walk is than the straight line (the "detour ratio").

Run:   python analysis/04_q6_straight_vs_network.py
"""

import geopandas as gpd
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import osmnx as ox
from shapely.geometry import LineString

from config import *

SEED = 42          # fixed seed -> you get the SAME 30 points every time (viva!)
N_POINTS = 30

area = gpd.read_file(GPKG, layer="area").to_crs(CRS_UTM)
services = gpd.read_file(GPKG, layer="services").to_crs(CRS_UTM)
buildings = gpd.read_file(GPKG, layer="buildings").to_crs(CRS_UTM)

G = ox.convert.to_undirected(ox.project_graph(
    ox.load_graphml(OUT / f"{AREA_SLUG}_walk.graphml"), to_crs=CRS_UTM))
# snap each clinic to its nearest street node, and remember how far that was
services["node"], services["snap_m"] = ox.distance.nearest_nodes(
    G, services.geometry.x, services.geometry.y, return_dist=True)

# 1) 30 random points inside the ward
points = area.sample_points(N_POINTS, rng=SEED).explode(index_parts=False)
points = gpd.GeoDataFrame(geometry=points.values, crs=CRS_UTM).reset_index(drop=True)
points["node"], points["snap_m"] = ox.distance.nearest_nodes(
    G, points.geometry.x, points.geometry.y, return_dist=True)

rows = []
for i, p in points.iterrows():
    # A) straight-line distance to every clinic -> pick the smallest
    straight = services.distance(p.geometry)
    s_idx = straight.idxmin()

    # B) walking distance from this point's node to every node (one Dijkstra)
    lengths = nx.single_source_dijkstra_path_length(G, p["node"], weight="length")
    walk = services["node"].map(lengths).astype(float)   # NaN if unreachable
    # full walk = point -> street + along the streets + street -> clinic
    walk = p["snap_m"] + walk + services["snap_m"]
    n_idx = walk.idxmin()

    rows.append({
        "pt": i + 1,
        "straight_nearest": services.loc[s_idx, "name"],
        "straight_m": round(straight[s_idx]),
        "network_nearest": services.loc[n_idx, "name"],
        "network_m": round(walk[n_idx]),
        # detour ratio = walking distance / straight distance to the SAME clinic
        "ratio": round(walk[n_idx] / max(straight[n_idx], 1), 2),
        "different": s_idx != n_idx,
        "n_idx": n_idx,
    })

res = gpd.GeoDataFrame(rows, geometry=points.geometry, crs=CRS_UTM)
print(res.drop(columns=["geometry", "n_idx"]).to_string(index=False))
print("\n=========== Q6 RESULTS ===========")
print("points where nearest clinic is DIFFERENT:", int(res["different"].sum()), "of", N_POINTS)
print("median detour ratio:", round(res["ratio"].median(), 2))
print("maximum detour ratio:", res["ratio"].max())

# 2) map the worst case (largest ratio) and save its route
w = res.loc[res["ratio"].idxmax()]
target = services.loc[w["n_idx"]]
route = nx.shortest_path(G, points.loc[w["pt"] - 1, "node"], target["node"], weight="length")
route_line = LineString([(G.nodes[n]["x"], G.nodes[n]["y"]) for n in route])
straight_line = LineString([w.geometry, target.geometry])

fig, ax = plt.subplots(figsize=(9, 9))
buildings.plot(ax=ax, color="#dddddd")
area.boundary.plot(ax=ax, color="black", linewidth=1)
gpd.GeoSeries([route_line], crs=CRS_UTM).plot(ax=ax, color="red", linewidth=3, label="walking route")
gpd.GeoSeries([straight_line], crs=CRS_UTM).plot(ax=ax, color="blue", linestyle="--", label="straight line")
gpd.GeoSeries([w.geometry], crs=CRS_UTM).plot(ax=ax, color="black", markersize=60)
gpd.GeoSeries([target.geometry], crs=CRS_UTM).plot(ax=ax, color="green", markersize=80)
pad = 400
x0, y0, x1, y1 = route_line.bounds
ax.set_xlim(x0 - pad, x1 + pad); ax.set_ylim(y0 - pad, y1 + pad)
ax.set_title(f"Q6 worst case: point {w['pt']}, ratio {w['ratio']} -> {target['name']}")
ax.legend()
out_png = ROOT / "docs" / "q6_worst_case.png"
out_png.parent.mkdir(exist_ok=True)
plt.savefig(out_png, dpi=150)
print("worst-case map saved to", out_png)
print("TIP: open the PNG and a satellite view to NAME the barrier (river, canal, hill, campus...)")

gpd.GeoDataFrame({"what": ["route", "straight"]},
                 geometry=[route_line, straight_line], crs=CRS_UTM).to_crs(CRS_WGS84).to_file(
    GPKG, layer="q6_worst_case", driver="GPKG")
res.drop(columns="n_idx").to_crs(CRS_WGS84).to_file(GPKG, layer="q6_points", driver="GPKG")
