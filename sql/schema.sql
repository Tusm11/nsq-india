
CREATE TABLE nsq_alerts (
    id              BIGSERIAL PRIMARY KEY,
    source_period   DATE NOT NULL,
    source_url      TEXT,
    source_type     TEXT NOT NULL DEFAULT 'cdsco_central',
    s_no            INT,
    page            INT,
    product         TEXT NOT NULL,
    batch           TEXT NOT NULL,
    mfg_date        TEXT,
    exp_date        TEXT,
    manufacturer    TEXT NOT NULL,
    nsq_result      TEXT,
    reported_by     TEXT,
    extracted_at    TIMESTAMPTZ DEFAULT now(),
    UNIQUE (source_type, source_period, s_no)
);

CREATE INDEX idx_batch ON nsq_alerts (batch);
CREATE INDEX idx_product ON nsq_alerts (product);
CREATE INDEX idx_manufacturer ON nsq_alerts (manufacturer);
CREATE INDEX idx_period ON nsq_alerts (source_period);