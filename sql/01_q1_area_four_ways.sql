-- =====================================================================
-- Q1. One area, four areas
-- The SAME polygon gives DIFFERENT areas depending on the CRS we use.
-- Run in pgAdmin / psql:  docker compose exec postgis psql -U gis -d webgis -f /sql/01_q1_area_four_ways.sql
-- =====================================================================

SELECT
  -- (1) area on raw lat/lon -> unit is "square degrees" (meaningless!)
  ST_Area(geom)                                    AS area_4326_sq_deg,

  -- (2) geography type -> PostGIS measures on the real earth (spheroid), in m2
  ST_Area(geom::geography) / 1e6                   AS area_geography_km2,

  -- (3) UTM zone 43N (EPSG:32643) -> metres, very little distortion here
  ST_Area(ST_Transform(geom, 32643)) / 1e6         AS area_utm_km2,

  -- (4) Web Mercator (EPSG:3857) -> metres, but stretched away from the equator
  ST_Area(ST_Transform(geom, 3857)) / 1e6          AS area_3857_km2,

  -- ratio 3857 / UTM
  ST_Area(ST_Transform(geom, 3857)) / ST_Area(ST_Transform(geom, 32643)) AS ratio_3857_vs_utm,

  -- theory: Mercator scales lengths by 1/cos(lat), so AREAS by 1/cos^2(lat)
  1 / power(cos(radians(ST_Y(ST_Centroid(geom)))), 2)                   AS one_over_cos2_lat,

  ST_Y(ST_Centroid(geom))                          AS centre_latitude
FROM area;
