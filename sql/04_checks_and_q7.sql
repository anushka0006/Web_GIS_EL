-- =====================================================================
-- Useful checks after running analysis/03_access_analysis.py
-- (tables hex_r8, hex_r9, isochrones, buffers are created by that script)
-- =====================================================================

-- Table sizes
SELECT 'services' t, count(*) FROM services UNION ALL
SELECT 'buildings', count(*) FROM buildings UNION ALL
SELECT 'hex_r9',    count(*) FROM hex_r9;

-- Q7: share of population beyond 15 min, using H3 res 9 cell centres
SELECT round(100.0 * sum(pop) FILTER (WHERE NOT ok_normal) / sum(pop), 1) AS pct_beyond_normal,
       round(100.0 * sum(pop) FILTER (WHERE NOT ok_senior) / sum(pop), 1) AS pct_beyond_senior
FROM hex_r9;

-- Q7: the worst-served populated cell
SELECT h3, dist_m, pop
FROM hex_r9
WHERE pop > 0
ORDER BY dist_m DESC
LIMIT 1;

-- Q8: cells that are fine for a normal adult but NOT for a senior
SELECT h3, dist_m, pop
FROM hex_r9
WHERE ok_normal AND NOT ok_senior
ORDER BY pop DESC;

-- pg_tileserv / pg_featureserv need a spatial index for speed
CREATE INDEX IF NOT EXISTS hex_r9_geom_gist   ON hex_r9   USING GIST (geom);
CREATE INDEX IF NOT EXISTS services_geom_gist ON services USING GIST (geom);
CREATE INDEX IF NOT EXISTS buildings_geom_gist ON buildings USING GIST (geom);
