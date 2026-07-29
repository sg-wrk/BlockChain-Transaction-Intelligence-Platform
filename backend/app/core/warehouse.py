"""Warehouse writer + reporting reader.

Primary target: PostgreSQL, layered as raw -> stage -> curated -> audit.
Fallback: local JSONL (used when Postgres is unreachable or WAREHOUSE_MODE != postgres),
so the demo keeps working without any database.

Sensitive off-chain fields (client name) are encrypted at rest.
The blockchain tx hash is public and stored in clear.
"""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from app.config import settings
from app.core import crypto, db

ROOT = next(
    (p for p in Path(__file__).resolve().parents if (p / "sample_data").is_dir()),
    Path(__file__).resolve().parents[3],
)
LOCAL_WAREHOUSE_FILE = ROOT / "sample_data" / "generated" / "warehouse_records.jsonl"


def _utc_iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_insight_record(payload: Dict[str, Any]) -> Dict[str, Any]:
    if db.is_enabled():
        try:
            return _write_postgres(payload)
        except Exception as exc:  # pragma: no cover - depends on live DB
            fallback = _write_local(payload)
            fallback["postgres_error"] = str(exc)
            fallback["mode"] = "local_jsonl_fallback"
            return fallback
    return _write_local(payload)


# ---------------------------------------------------------------------------
# PostgreSQL layered write
# ---------------------------------------------------------------------------
def _write_postgres(payload: Dict[str, Any]) -> Dict[str, Any]:
    decoded = payload.get("decoded", {}) or {}
    enriched = payload.get("enriched", {}) or {}
    client = enriched.get("client", {}) or {}
    onchain = decoded.get("onchain", {}) or {}
    tx = onchain.get("transaction") or {}
    receipt = onchain.get("receipt") or {}
    block = onchain.get("block") or {}

    tx_hash = decoded.get("hash") or payload.get("hash")
    run_id = uuid.uuid4().hex
    rules = payload.get("triggered_rules", []) or []

    block_ts = None
    if block.get("timestamp"):
        try:
            block_ts = int(block["timestamp"], 16)
        except Exception:
            block_ts = None

    value_wei = None
    if tx.get("value"):
        try:
            value_wei = int(tx["value"], 16)
        except Exception:
            value_wei = None

    sensitive_enc = {
        "client_name": crypto.encrypt_field(client.get("name")),
        "key_ref": crypto.key_ref(),
    }

    with db.get_connection() as conn:
        with conn.cursor() as cur:
            # RAW
            cur.execute(
                """
                INSERT INTO raw.onchain_transactions
                    (tx_hash, scenario_hash, block_number, block_timestamp,
                     from_addr, to_addr, value_wei, receipt_status, raw_payload, ingestion_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (tx_hash) DO UPDATE SET
                    scenario_hash = EXCLUDED.scenario_hash,
                    block_number = EXCLUDED.block_number,
                    block_timestamp = EXCLUDED.block_timestamp,
                    from_addr = EXCLUDED.from_addr,
                    to_addr = EXCLUDED.to_addr,
                    value_wei = EXCLUDED.value_wei,
                    receipt_status = EXCLUDED.receipt_status,
                    raw_payload = EXCLUDED.raw_payload,
                    ingestion_id = EXCLUDED.ingestion_id
                """,
                (
                    tx_hash,
                    decoded.get("scenario_hash"),
                    tx.get("blockNumber"),
                    block_ts,
                    tx.get("from"),
                    tx.get("to"),
                    value_wei,
                    receipt.get("status"),
                    json.dumps(onchain) if onchain else None,
                    run_id,
                ),
            )

            cur.execute(
                """
                INSERT INTO raw.offchain_context (tx_hash, client_id, snapshot, source, ingestion_id)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    tx_hash,
                    decoded.get("client_id"),
                    json.dumps(enriched),
                    "enricher",
                    run_id,
                ),
            )

            # STAGE
            cur.execute(
                """
                INSERT INTO stage.transactions
                    (tx_hash, transaction_id, scenario_hash, client_id, amount, event_time,
                     hour_of_day, function_name, pattern, quality_flags, sensitive_enc)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (tx_hash) DO UPDATE SET
                    transaction_id = EXCLUDED.transaction_id,
                    scenario_hash = EXCLUDED.scenario_hash,
                    client_id = EXCLUDED.client_id,
                    amount = EXCLUDED.amount,
                    event_time = EXCLUDED.event_time,
                    hour_of_day = EXCLUDED.hour_of_day,
                    function_name = EXCLUDED.function_name,
                    pattern = EXCLUDED.pattern,
                    quality_flags = EXCLUDED.quality_flags,
                    sensitive_enc = EXCLUDED.sensitive_enc,
                    updated_at = now()
                """,
                (
                    tx_hash,
                    decoded.get("transaction_id"),
                    decoded.get("scenario_hash"),
                    decoded.get("client_id"),
                    decoded.get("amount"),
                    decoded.get("datetime"),
                    decoded.get("hour"),
                    decoded.get("function"),
                    decoded.get("pattern"),
                    json.dumps({"lookup_type": decoded.get("lookup_type")}),
                    json.dumps(sensitive_enc),
                ),
            )

            if client:
                cur.execute(
                    """
                    INSERT INTO stage.client_registry
                        (client_id, name_enc, balance, daily_limit,
                         expected_window_start, expected_window_end)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (client_id) DO UPDATE SET
                        name_enc = EXCLUDED.name_enc,
                        balance = EXCLUDED.balance,
                        daily_limit = EXCLUDED.daily_limit,
                        expected_window_start = EXCLUDED.expected_window_start,
                        expected_window_end = EXCLUDED.expected_window_end,
                        updated_at = now()
                    """,
                    (
                        client.get("client_id"),
                        crypto.encrypt_field(client.get("name")),
                        client.get("balance"),
                        client.get("daily_limit"),
                        client.get("expected_window_start"),
                        client.get("expected_window_end"),
                    ),
                )

            # CURATED
            cur.execute(
                """
                INSERT INTO curated.transaction_intelligence
                    (tx_hash, transaction_id, client_id, amount, event_time,
                     risk_score, risk_level, summary, model_mode, run_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (tx_hash) DO UPDATE SET
                    transaction_id = EXCLUDED.transaction_id,
                    client_id = EXCLUDED.client_id,
                    amount = EXCLUDED.amount,
                    event_time = EXCLUDED.event_time,
                    risk_score = EXCLUDED.risk_score,
                    risk_level = EXCLUDED.risk_level,
                    summary = EXCLUDED.summary,
                    model_mode = EXCLUDED.model_mode,
                    run_id = EXCLUDED.run_id,
                    updated_at = now()
                """,
                (
                    tx_hash,
                    decoded.get("transaction_id"),
                    decoded.get("client_id"),
                    decoded.get("amount"),
                    decoded.get("datetime"),
                    payload.get("risk_score"),
                    payload.get("risk_level"),
                    payload.get("summary"),
                    settings.ai_mode,
                    run_id,
                ),
            )

            for rule in rules:
                cur.execute(
                    """
                    INSERT INTO curated.rule_evaluations
                        (tx_hash, rule_code, rule_name, severity, score, evidence, run_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (tx_hash, rule_code) DO UPDATE SET
                        rule_name = EXCLUDED.rule_name,
                        severity = EXCLUDED.severity,
                        score = EXCLUDED.score,
                        evidence = EXCLUDED.evidence,
                        run_id = EXCLUDED.run_id,
                        evaluated_at = now()
                    """,
                    (
                        tx_hash,
                        rule.get("code"),
                        rule.get("name"),
                        rule.get("severity"),
                        rule.get("score"),
                        json.dumps(rule.get("evidence", {})),
                        run_id,
                    ),
                )

            # AUDIT
            cur.execute(
                """
                INSERT INTO audit.pipeline_events (run_id, tx_hash, stage, status, details)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    run_id,
                    tx_hash,
                    "warehouse_write",
                    "success",
                    json.dumps(
                        {
                            "rule_count": len(rules),
                            "risk_level": payload.get("risk_level"),
                            "encryption": crypto.key_ref(),
                        }
                    ),
                ),
            )

    return {
        "mode": "postgres",
        "status": "written",
        "run_id": run_id,
        "layers": ["raw", "stage", "curated", "audit"],
        "encryption": crypto.key_ref(),
    }


# ---------------------------------------------------------------------------
# Local JSONL fallback
# ---------------------------------------------------------------------------
def _write_local(payload: Dict[str, Any]) -> Dict[str, Any]:
    LOCAL_WAREHOUSE_FILE.parent.mkdir(parents=True, exist_ok=True)
    decoded = payload.get("decoded", {}) or {}

    record = {
        "ingested_at": _utc_iso_now(),
        "transaction_id": decoded.get("transaction_id"),
        "scenario_hash": decoded.get("scenario_hash"),
        "client_id": decoded.get("client_id"),
        "amount": decoded.get("amount"),
        "timestamp": decoded.get("datetime"),
        "method": decoded.get("method"),
        "method_signature": decoded.get("method_signature"),
        "token": decoded.get("token"),
        "network": decoded.get("network"),
        "counterparty": decoded.get("counterparty"),
        "settlement_reference": decoded.get("settlement_reference"),
        "risk_score": payload.get("risk_score"),
        "risk_level": payload.get("risk_level"),
        "triggered_rules": payload.get("triggered_rules", []),
        "summary": payload.get("summary"),
    }

    with LOCAL_WAREHOUSE_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")

    return {
        "mode": "local_jsonl",
        "status": "written",
        "target": str(LOCAL_WAREHOUSE_FILE.relative_to(ROOT)).replace("\\", "/"),
    }


# ---------------------------------------------------------------------------
# Reporting reads (30-day pack)
# ---------------------------------------------------------------------------
def fetch_reporting_records(client_id: str, days: int = 30) -> List[Dict[str, Any]]:
    if db.is_enabled():
        try:
            return _fetch_postgres_reporting(client_id, days)
        except Exception:
            return _fetch_local_reporting(client_id)
    return _fetch_local_reporting(client_id)


def _fetch_postgres_reporting(client_id: str, days: int) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    with db.get_connection() as conn:
        with db.dict_cursor(conn) as cur:
            cur.execute(
                """
                SELECT tx_hash, transaction_id, client_id, amount, event_time,
                       risk_score, risk_level, summary, rule_count
                FROM reporting.client_30day
                WHERE client_id = %s
                  AND event_time >= now() - (%s || ' days')::interval
                ORDER BY event_time DESC
                """,
                (client_id, days),
            )
            for row in cur.fetchall():
                record = dict(row)
                if record.get("amount") is not None:
                    record["amount"] = float(record["amount"])
                if record.get("event_time") is not None:
                    record["event_time"] = record["event_time"].isoformat()
                rows.append(record)
    return rows


def _fetch_local_reporting(client_id: str) -> List[Dict[str, Any]]:
    if not LOCAL_WAREHOUSE_FILE.exists():
        return []
    rows: List[Dict[str, Any]] = []
    with LOCAL_WAREHOUSE_FILE.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except Exception:
                continue
            if record.get("client_id") != client_id:
                continue
            rows.append(
                {
                    "tx_hash": record.get("transaction_id"),
                    "transaction_id": record.get("transaction_id"),
                    "client_id": record.get("client_id"),
                    "amount": record.get("amount"),
                    "event_time": record.get("timestamp"),
                    "ingested_at": record.get("ingested_at"),
                    "method": record.get("method"),
                    "method_signature": record.get("method_signature"),
                    "token": record.get("token"),
                    "network": record.get("network"),
                    "counterparty": record.get("counterparty"),
                    "settlement_reference": record.get("settlement_reference"),
                    "risk_score": record.get("risk_score"),
                    "risk_level": record.get("risk_level"),
                    "summary": record.get("summary"),
                    "triggered_rules": record.get("triggered_rules", []),
                    "rule_count": len(record.get("triggered_rules", [])),
                }
            )
    return rows
