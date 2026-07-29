-- BlockVision - Postgres warehouse (no BigQuery required)
-- Layered zones modelled as schemas: raw -> stage -> curated -> audit -> reporting
-- Idempotent: safe to run on every startup.

CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS stage;
CREATE SCHEMA IF NOT EXISTS curated;
CREATE SCHEMA IF NOT EXISTS audit;
CREATE SCHEMA IF NOT EXISTS reporting;

-- ---------------------------------------------------------------------------
-- RAW: immutable, source-shaped landing
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS raw.onchain_transactions (
    tx_hash          TEXT PRIMARY KEY,
    scenario_hash    TEXT,
    block_number     TEXT,
    block_timestamp  BIGINT,
    from_addr        TEXT,
    to_addr          TEXT,
    value_wei        NUMERIC,
    receipt_status   TEXT,
    raw_payload      JSONB,
    ingestion_id     TEXT,
    ingested_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.offchain_context (
    id            BIGSERIAL PRIMARY KEY,
    tx_hash       TEXT,
    client_id     TEXT,
    snapshot      JSONB,
    source        TEXT,
    ingestion_id  TEXT,
    ingested_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- STAGE: typed, cleaned, sensitive fields encrypted at rest
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS stage.transactions (
    tx_hash         TEXT PRIMARY KEY,
    transaction_id  TEXT,
    scenario_hash   TEXT,
    client_id       TEXT,
    amount          NUMERIC,
    currency        TEXT DEFAULT 'USD',
    event_time      TIMESTAMPTZ,
    hour_of_day     INTEGER,
    function_name   TEXT,
    pattern         TEXT,
    quality_flags   JSONB,
    sensitive_enc   JSONB,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS stage.client_registry (
    client_id             TEXT PRIMARY KEY,
    name_enc              TEXT,
    balance               NUMERIC,
    daily_limit           NUMERIC,
    expected_window_start INTEGER,
    expected_window_end   INTEGER,
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- CURATED: business + scoring output (serving layer)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS curated.transaction_intelligence (
    tx_hash         TEXT PRIMARY KEY,
    transaction_id  TEXT,
    client_id       TEXT,
    amount          NUMERIC,
    event_time      TIMESTAMPTZ,
    risk_score      INTEGER,
    risk_level      TEXT,
    summary         TEXT,
    model_mode      TEXT,
    run_id          TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_ti_client   ON curated.transaction_intelligence (client_id);
CREATE INDEX IF NOT EXISTS idx_ti_level    ON curated.transaction_intelligence (risk_level);
CREATE INDEX IF NOT EXISTS idx_ti_created  ON curated.transaction_intelligence (created_at);

CREATE TABLE IF NOT EXISTS curated.rule_evaluations (
    id            BIGSERIAL PRIMARY KEY,
    tx_hash       TEXT NOT NULL,
    rule_code     TEXT NOT NULL,
    rule_name     TEXT,
    severity      TEXT,
    score         INTEGER,
    evidence      JSONB,
    run_id        TEXT,
    evaluated_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (tx_hash, rule_code)
);

CREATE INDEX IF NOT EXISTS idx_rule_tx ON curated.rule_evaluations (tx_hash);

-- ---------------------------------------------------------------------------
-- AUDIT: lineage + access trail
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS audit.pipeline_events (
    id          BIGSERIAL PRIMARY KEY,
    run_id      TEXT,
    tx_hash     TEXT,
    stage       TEXT,
    status      TEXT,
    details     JSONB,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_audit_tx ON audit.pipeline_events (tx_hash);

CREATE TABLE IF NOT EXISTS audit.access_log (
    id          BIGSERIAL PRIMARY KEY,
    user_role   TEXT,
    action      TEXT,
    tx_hash     TEXT,
    request_id  TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- REPORTING: serving view for 30-day compliance packs
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW reporting.client_30day AS
SELECT
    ti.tx_hash,
    ti.transaction_id,
    ti.client_id,
    ti.amount,
    COALESCE(ti.event_time, ti.created_at) AS event_time,
    ti.risk_score,
    ti.risk_level,
    ti.summary,
    ti.model_mode,
    ti.created_at,
    COUNT(re.id) AS rule_count
FROM curated.transaction_intelligence ti
LEFT JOIN curated.rule_evaluations re ON re.tx_hash = ti.tx_hash
GROUP BY
    ti.tx_hash, ti.transaction_id, ti.client_id, ti.amount,
    ti.event_time, ti.risk_score, ti.risk_level, ti.summary,
    ti.model_mode, ti.created_at;
