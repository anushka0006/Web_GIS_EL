-- =====================================================================
-- Q2. Indexes and query plans
-- Count buildings within 500 m of each healthcare place.
-- We run the SAME query 3 times and compare the EXPLAIN ANALYZE output.
-- =====================================================================

-- ---------- Run 1: WITHOUT a spatial index ---------------------------
DROP INDEX IF EXISTS buildings_utm_geom_gist;
DROP INDEX IF EXISTS idx_buildings_utm_geom;

EXPLAIN ANALYZE
SELECT s.sid, s.name, count(b.*) AS buildings_500m
FROM services_utm s
JOIN buildings_utm b
  ON ST_DWithin(s.geom, b.geom, 500)        -- 500 metres (UTM unit = metre)
GROUP BY s.sid, s.name;
-- Look for: "Seq Scan on buildings_utm"  and the "Execution Time"


-- ---------- Run 2: WITH a GiST spatial index -------------------------
CREATE INDEX buildings_utm_geom_gist ON buildings_utm USING GIST (geom);
ANALYZE buildings_utm;                      -- refresh table statistics

EXPLAIN ANALYZE
SELECT s.sid, s.name, count(b.*) AS buildings_500m
FROM services_utm s
JOIN buildings_utm b
  ON ST_DWithin(s.geom, b.geom, 500)
GROUP BY s.sid, s.name;
-- Look for: "Index Scan using buildings_utm_geom_gist" and the new time.
-- ST_DWithin first compares BOUNDING BOXES using the index (fast),
-- then checks the exact distance only for the few candidates left.


-- ---------- Run 3: ST_Distance(...) < 500, index still present -------
EXPLAIN ANALYZE
SELECT s.sid, s.name, count(b.*) AS buildings_500m
FROM services_utm s
JOIN buildings_utm b
  ON ST_Distance(s.geom, b.geom) < 500
GROUP BY s.sid, s.name;
-- The index is NOT used: ST_Distance must compute the exact distance
-- for EVERY pair (services x buildings) - it cannot be turned into a
-- bounding-box test, so the plan goes back to a Seq Scan / Nested Loop.
