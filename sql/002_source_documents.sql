CREATE TABLE source_documents (
    id              BIGSERIAL PRIMARY KEY,
    source_type     TEXT NOT NULL,              -- 'cdsco_central', 'cdsco_state', etc.
    title           TEXT NOT NULL,              -- as shown on CDSCO page
    url             TEXT NOT NULL UNIQUE,       -- the PDF URL (natural key)
    release_date    DATE,                       -- date shown next to title on CDSCO page
    source_period   DATE,                       -- the month the PDF covers (parsed from title)
    file_size_bytes BIGINT,
    sha256          TEXT,                       -- computed after download
    local_path      TEXT,                       -- where we saved it

    status          TEXT NOT NULL DEFAULT 'discovered',
                    -- discovered -> downloaded -> processed -> failed

    discovered_at   TIMESTAMPTZ DEFAULT now(),
    downloaded_at   TIMESTAMPTZ,
    processed_at    TIMESTAMPTZ,
    error_message   TEXT,

    CONSTRAINT valid_status CHECK (status IN ('discovered', 'downloaded', 'processed', 'failed'))
);

CREATE INDEX idx_src_status ON source_documents (status);
CREATE INDEX idx_src_type ON source_documents (source_type);
CREATE INDEX idx_src_period ON source_documents (source_period);
