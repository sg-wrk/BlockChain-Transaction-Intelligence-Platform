-- Off-chain (bank-side) tables + customer risk, kept separate from on-chain facts.
-- On-chain proves the event; off-chain explains business meaning (KYC, limits, ledger).
-- Idempotent: safe to run on every startup.

-- ---------------------------------------------------------------------------
-- RAW off-chain: bank customer master (never exists on chain)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS raw.offchain_customers (
    client_id             TEXT PRIMARY KEY,
    name_enc              TEXT,
    kyc_status            TEXT,
    account_type          TEXT,
    balance               NUMERIC,
    daily_limit           NUMERIC,
    expected_window_start INTEGER,
    expected_window_end   INTEGER,
    ingestion_id          TEXT,
    ingested_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- RAW off-chain: bank ledger snapshot used for reconciliation vs chain
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS raw.offchain_ledger (
    id                BIGSERIAL PRIMARY KEY,
    client_id         TEXT,
    asset             TEXT,
    off_chain_balance NUMERIC,
    on_chain_balance  NUMERIC,
    recon_delta       NUMERIC,
    reconciled        BOOLEAN,
    ingestion_id      TEXT,
    snapshot_time     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_offledger_client ON raw.offchain_ledger (client_id);

-- ---------------------------------------------------------------------------
-- CURATED: rolling customer behavior risk (distinct from per-transaction risk)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS curated.customer_risk (
    id                   BIGSERIAL PRIMARY KEY,
    client_id            TEXT NOT NULL,
    window_start         TIMESTAMPTZ,
    window_end           TIMESTAMPTZ,
    window_days          INTEGER,
    customer_risk_score  INTEGER,
    customer_risk_level  TEXT,
    features             JSONB,
    computed_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_custrisk_client ON curated.customer_risk (client_id);
