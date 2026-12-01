# Study note outlines. REWRITE IN YOUR OWN WORDS

Make 4 files (`S1_ogc_crs.md`, `S2_tiles_indexes.md`, `S3_measuring_access.md`, `S4_docker_k8s.md`),
one page each, with ONE diagram you drew yourself. Use these points as a checklist only.
Add screenshots of 2 finished Killercoda / Play-with-Docker labs here too.

## S1. OGC services and CRS
- WMS = server returns a **picture**; WFS = server returns the **features** (data); WCS = returns **raster data** (values, not a picture); OGC API – Features = WFS rebuilt as a simple REST/JSON web API
- WMS 1.1.1 uses `SRS=` and always lon,lat; WMS 1.3.0 uses `CRS=` and follows the EPSG axis order → for EPSG:4326 that is **lat,lon**
- WFS 2.0 filters (CQL / FES): ask only for the features you need
- EPSG:4326 = degrees; 3857 = Web Mercator metres (stretched); UTM = true metres in one 6° zone
- Diagram idea: the same BBOX numbers drawn on two axes (x=lon vs x=lat)

## S2. Tiles and indexes
- XYZ scheme: zoom z has 2^z × 2^z tiles of 256 px; z+1 → each tile splits in 4
- Raster tiles (PNG pictures) vs vector tiles (MVT: geometry + attributes, styled in the browser); PMTiles = all tiles in one file, read with HTTP Range requests
- GiST index = R-tree of bounding boxes; query first checks boxes (fast), then the exact geometry
- H3: hexagons, every neighbour is the same distance away; resolution 8 ≈ 0.74 km², 9 ≈ 0.11 km²
- Diagram idea: R-tree boxes, or the tile pyramid

## S3. Measuring access
- Straight-line (Euclidean) distance vs network distance along streets; detour ratio
- Isochrone = area reachable in N minutes; walking speed assumptions (4.8 vs 3.6 km/h for seniors)
- MAUP: results change with the size (scale effect) and shape (zoning effect) of the units
- Diagram idea: a circle buffer vs a star-shaped isochrone cut by a river

## S4. Docker and Kubernetes
- Image (recipe, read-only layers) vs container (a running copy); every Dockerfile line = a layer
- Multi-stage build: build tools stay in stage 1, final image only has what it needs
- Compose: many containers on one network, reached by service name
- Pod, Deployment (stateless copies), StatefulSet (stable name + own disk), Service (fixed address), Secret, PVC (a disk claim)
- Self-healing: the controller recreates deleted pods; a DB needs a PVC or its data dies with the pod
- Diagram idea: kind cluster → StatefulSet postgis-0 → PVC; Deployment client ×2 → Service
