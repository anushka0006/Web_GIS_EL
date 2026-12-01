# Clinic Walk Map: can seniors in Kothrud, Pune walk to healthcare?

**Public map:** `https://<your-username>.github.io/<repo-name>/`  ← put your real URL here after the first deploy

A Web GIS that answers one planning question for **senior citizens (60+)**:
*which residents of Kothrud (PMC Admin Ward 03) cannot walk to a healthcare place within 15 minutes, and why?*

| Item | Value |
|---|---|
| Area | PMC Admin Ward 03, Kothrud Karveroad, Pune (urban) |
| Service | Healthcare: `amenity=hospital/clinic/doctors`, `healthcare=*` |
| CRS | EPSG:4326 for storage/web, **EPSG:32643** (UTM 43N) for metres |
| Threshold | 15 min: 1200 m at 4.8 km/h (adult), 900 m at 3.6 km/h (senior) |

## How to run it
Full step-by-step instructions in easy words are in **[GUIDE.md](GUIDE.md)**. Short version:

```powershell
pip install -r requirements.txt
```
```powershell
copy .env.example .env
```
```powershell
docker compose up -d
```
```powershell
python analysis\01_get_data.py
```
```powershell
python analysis\02_load_postgis.py
```
```powershell
python analysis\05_dem_clip.py
```
```powershell
python analysis\03_access_analysis.py
```
```powershell
python analysis\04_q6_straight_vs_network.py
```
Then set up GeoServer (GUIDE step 7) and open http://localhost:8081

## Repository layout
```
analysis/   Python scripts, Phases 1 and 3 (config.py holds every setting)
sql/        SQL for Q1, Q2, Q3, Q7
sld/        GeoServer style (named vs unnamed clinics)
client/     MapLibre web map + multi-stage Dockerfile + nginx.conf
k8s/        Kubernetes manifests (PostGIS StatefulSet + client Deployment)
study/      four study notes (own words) + lab screenshots
docs/       screenshots and figures used in ANSWERS.md
.github/workflows/deploy.yml   builds PMTiles and deploys to GitHub Pages
```

## Data sources
- OpenStreetMap contributors (ODbL), via Overpass API and OSMnx
- DataMeet Pune ward boundaries (CC BY-SA 2.5 IN): github.com/datameet/Municipal_Spatial_Data
- WorldPop 2020 constrained population, 100 m (CC BY 4.0)
- Copernicus DEM GLO-30 (© DLR / ESA, via AWS Open Data)

## Tools and tutorials used
OSMnx docs, GeoPandas docs, H3 docs (h3geo.org), PostGIS manual, GeoServer user manual,
pg_tileserv / pg_featureserv docs (Crunchy Data), MapLibre GL JS examples, PMTiles docs (Protomaps),
Docker "Get started", Kubernetes Basics, kind quick start. AI assistant (Claude) used for code scaffolding;
every line has been read, run and understood by me.

## Debugging log
*(fill in with something that really broke for you, for example:)*
- **What broke:** `01_get_data.py` crashed with `KeyError: "['osmid'] not in index"`.
- **Cause (log line):** OSMnx 2.x returns the index as `(element, id)`, not `osmid`.
- **Fix:** `reset_index().rename(columns={"id": "osmid"})`.
