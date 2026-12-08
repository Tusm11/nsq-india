-- Add long-tail aliases discovered after initial backfill.
-- Keep aliases specific enough to avoid cross-state false positives.

-- "V.P. Khedkar, Pune-Zone 2" -> Maharashtra FDA Laboratory
-- Pune-Zone is a unique Maharashtra FDA zoning term; safe.
UPDATE lab
SET aliases = aliases || ARRAY['pune-zone', 'pune- zone']::TEXT[]
WHERE name = 'FDA Laboratory, Mumbai';

-- Re-run the normalize to catch the newly aliased rows.
UPDATE nsq_alerts a
SET lab_id = l.id
FROM lab l
CROSS JOIN LATERAL unnest(l.aliases) AS alias
WHERE a.lab_id IS NULL
  AND a.reported_by IS NOT NULL
  AND REGEXP_REPLACE(LOWER(a.reported_by), '[^a-z0-9]+', '', 'g')
      LIKE
      '%' || REGEXP_REPLACE(LOWER(alias), '[^a-z0-9]+', '', 'g') || '%';
