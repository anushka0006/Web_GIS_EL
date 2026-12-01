# ANSWERS

> Fill every `<...>` with YOUR output. Every answer needs: the exact SQL/URL, the output (key lines),
> a screenshot where asked (save it in `docs/` and link it like `![](docs/q4_111.png)`), and 2–4 sentences.

**Area:** PMC Admin Ward 03, Kothrud Karveroad, Pune (urban) · **Service:** healthcare
(`amenity=hospital|clinic|doctors`, `healthcare=*`) · **UTM:** zone 43N, EPSG:32643 ·
**Threshold:** 15 min = 1200 m at 4.8 km/h · **Target users:** senior citizens (60+), 3.6 km/h = 900 m
**Population source:** <WorldPop 2020 constrained 100 m / building-area proxy>
**DEM:** Copernicus GLO-30 (30 m), used instead of SRTM because it needs no login

---

## Phase 1

### Q1. One area, four areas
SQL: [`sql/01_q1_area_four_ways.sql`](sql/01_q1_area_four_ways.sql)

| Method | Value | Unit |
|---|---|---|
| ST_Area(geom 4326) | <...> | square degrees |
| ST_Area(geography) | <...> | km² |
| ST_Area(UTM 32643) | <...> | km² |
| ST_Area(3857) | <...> | km² |
| 3857 / UTM | <...> | – |
| 1 / cos²(<lat>°) | <...> | – |

Explanation: <Mercator stretches lengths by 1/cos(lat), so areas by 1/cos²(lat), which is why the ratio matches.
Square degrees are not a real area. My earlier project measured distance in <...>.>

### Q2. Indexes and query plans
SQL: [`sql/02_q2_indexes.sql`](sql/02_q2_indexes.sql)

| Run | Scan node | Execution time |
|---|---|---|
| ST_DWithin, no index | <Seq Scan on buildings_utm> | <...> ms |
| ST_DWithin, GiST index | <Index Scan using buildings_utm_geom_gist> | <...> ms |
| ST_Distance < 500, index | <...> | <...> ms |

Explanation: <...>

### Q3. Data quality vs earlier source
SQL: [`sql/03_q3_data_quality.sql`](sql/03_q3_data_quality.sql)
- Without name: <...> of <...> (<...> %)
- Pairs within 25 m: <...>
- Earlier project's source for the same area had: <...>
- 5-service check (Street View / visit / official list):

| sid | name | result (correct / misplaced / closed) | how checked |
|---|---|---|---|
| | | | |

## Phase 2

### Q4. The axis-order trap
BoundingBox from `http://localhost:8080/geoserver/pune/wms?service=WMS&version=1.3.0&request=GetCapabilities`:
`<BoundingBox CRS="EPSG:4326" minx="<...>" miny="<...>" maxx="<...>" maxy="<...>"/>`

Use the SAME 4 numbers (A,B,C,D) in both:
```
http://localhost:8080/geoserver/pune/wms?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&LAYERS=pune:services,pune:area&STYLES=&SRS=EPSG:4326&BBOX=A,B,C,D&WIDTH=600&HEIGHT=600&FORMAT=image/png
http://localhost:8080/geoserver/pune/wms?SERVICE=WMS&VERSION=1.3.0&REQUEST=GetMap&LAYERS=pune:services,pune:area&STYLES=&CRS=EPSG:4326&BBOX=A,B,C,D&WIDTH=600&HEIGHT=600&FORMAT=image/png
```
![](docs/q4_111.png) ![](docs/q4_130.png)
Explanation: <WMS 1.3.0 follows the EPSG definition of 4326: axis order latitude, longitude. 1.1.1 always uses x=lon, y=lat ...>

### Q5. WFS with a filter, two formats
```
http://localhost:8080/geoserver/pune/ows?service=WFS&version=2.0.0&request=GetFeature&typeNames=pune:services&CQL_FILTER=name IS NOT NULL AND in_area=true&outputFormat=application/json
http://localhost:8080/geoserver/pune/ows?service=WFS&version=2.0.0&request=GetFeature&typeNames=pune:services&CQL_FILTER=name IS NOT NULL AND in_area=true&outputFormat=application/gml+xml; version=3.2
```
numberMatched: <...> · GeoJSON size: <...> KB · GML 3.2 size: <...> KB
First point, GeoJSON: <lon, lat> · GML 3.2 (EPSG:4326 URN): <lat, lon>
Explanation: <...>

## Phase 3

### Q6. Straight line vs street network
Script: [`analysis/04_q6_straight_vs_network.py`](analysis/04_q6_straight_vs_network.py) (seed 42, 30 points)
- Different nearest clinic: <...> / 30
- Median ratio: <...> · Max ratio: <...>
- Worst case: ![](docs/q6_worst_case.png). Barrier: <hill / canal / campus wall ...>
- My earlier project used straight-line distance, so for <...> % of points it showed the wrong "nearest".

### Q7. Coverage and the MAUP
Script: [`analysis/03_access_analysis.py`](analysis/03_access_analysis.py)

| Unit | % population beyond 1200 m |
|---|---|
| Straight-line buffer | <...> |
| Network, 100 m population pixels | <...> |
| Network, electoral wards (prabhags) | <...> |
| Network, H3 res 8 | <...> |
| Network, H3 res 9 | <...> |

Worst-served populated cell (res 9): `<h3 index>`. Explanation: <...>

### Q8. Who is the model for? (seniors)
Coverage at 4.8 km/h: <...> % · at 3.6 km/h: <...> % · **lost: <...> percentage points**
Where: <names of localities / map screenshot of cells with ok_normal = true and ok_senior = false>

## Phase 4

### Q9. Three ways to ship the same map

| Zoom | WMS PNG (req / KB / s) | WFS GeoJSON (req / KB / s) | MVT pg_tileserv (req / KB / s) |
|---|---|---|---|
| 12 | | | |
| 14 | | | |
| 16 | | | |

Explanation + earlier project comparison: <...>

## Phase 5

### Q10. Image size
| Image | Size |
|---|---|
| webgis-client:single (ubuntu, 1 stage) | <...> MB |
| webgis-client:1.0 (multi-stage, nginx:alpine) | <...> MB |

`docker history webgis-client:1.0`:
```
<paste>
```
Largest layer and why: <...>

### Q11. Self-healing and state
```
<kubectl get pods -w output with timestamps>
```
Back to Running after <...> s. Data survived: <yes/no>. With emptyDir: <...>. Why StatefulSet: <...>

### Q12. Static vs server deployment
PMTiles request Range header: `bytes=<...>` → status `<206>` · total KB at z14: <...> (pg_tileserv in Q9: <...>)
Two things only the server stack can do: <...> · One advantage of the static site: <...>
