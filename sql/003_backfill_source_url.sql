-- Backfill source_url on existing nsq_alerts rows from source_documents.
-- Safe to re-run; only touches rows where source_url is still NULL.
UPDATE nsq_alerts a
SET source_url = sd.url
FROM source_documents sd
WHERE a.source_type = sd.source_type
  AND a.source_period = sd.source_period
  AND a.source_url IS NULL;
