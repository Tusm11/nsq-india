-- Fields that the new CDSCO HTML endpoint (/Notifications/nsq-drugs/) provides
-- but the old PDF monthlies did not. All nullable so pre-2019 PDF rows stay valid.

ALTER TABLE nsq_alerts ADD COLUMN IF NOT EXISTS brand_name TEXT;
ALTER TABLE nsq_alerts ADD COLUMN IF NOT EXISTS reporting_source TEXT;  -- 'CDSCO Labs' | 'State Lab'
ALTER TABLE nsq_alerts ADD COLUMN IF NOT EXISTS reporting_month TEXT;   -- e.g. 'OCT-2026'

COMMENT ON COLUMN nsq_alerts.brand_name IS
    'Brand name from CDSCO HTML endpoint. PDFs embed this inside product text; HTML gives it as a separate field.';
COMMENT ON COLUMN nsq_alerts.reporting_source IS
    'High-level source category (CDSCO Labs vs State Lab). Separate from reported_by (the specific lab name).';
COMMENT ON COLUMN nsq_alerts.reporting_month IS
    'Reporting month/year string as CDSCO publishes it (e.g. OCT-2026). source_period is the canonical DATE.';

-- Index for the new filter dimension so /alerts?reporting_source=CDSCO%20Labs stays cheap
CREATE INDEX IF NOT EXISTS idx_reporting_source ON nsq_alerts (reporting_source);
CREATE INDEX IF NOT EXISTS idx_brand_name ON nsq_alerts (brand_name);
