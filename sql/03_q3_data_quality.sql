-- =====================================================================
-- Q3. Data quality
-- =====================================================================

-- (a) How many services have NO name? (only those inside the ward)
SELECT
  count(*)                                         AS total_services,
  count(*) FILTER (WHERE name IS NULL OR name = '') AS without_name,
  round(100.0 * count(*) FILTER (WHERE name IS NULL OR name = '') / count(*), 1) AS pct_without_name
FROM services
WHERE in_area;

-- (b) How many PAIRS of services are within 25 m of each other?
--     (often the same clinic mapped twice, or clinics in the same building)
--     a.sid < b.sid  -> each pair is counted only once, and not with itself
SELECT count(*) AS pairs_within_25m
FROM services_utm a
JOIN services_utm b
  ON a.sid < b.sid
 AND ST_DWithin(a.geom, b.geom, 25)
WHERE a.in_area AND b.in_area;

-- (c) List those pairs, so you can check them on street imagery
SELECT a.sid, a.name AS name_a, b.sid, b.name AS name_b,
       round(ST_Distance(a.geom, b.geom)::numeric, 1) AS metres
FROM services_utm a
JOIN services_utm b
  ON a.sid < b.sid AND ST_DWithin(a.geom, b.geom, 25)
WHERE a.in_area AND b.in_area
ORDER BY metres;

-- (d) Pick 5 random named services to verify against a 2nd source
--     (Google Street View / a site visit / PMC hospital list)
SELECT sid, name, type, ST_Y(geom) AS lat, ST_X(geom) AS lon
FROM services
WHERE in_area AND name IS NOT NULL
ORDER BY md5(sid::text)      -- "random" but the same every time
LIMIT 5;
