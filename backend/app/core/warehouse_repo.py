"""Warehouse repository: single read/write interface for query-time access.

When Postgres is available it reads the ingested on-chain + off-chain tables.
When it is not (host/dev without DB), it falls back to the sample_data files,
which act as the "already ingested" store so the demo still works.
"""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.core import crypto, db

# Resolve the data root in a layout-independent way: the container copies
# backend/app -> /app/app (one level shallower than the host repo), so a fixed
# parents[N] overshoots. Walk up to the first directory containing sample_data.
ROOT = next(
    (p for p in Path(__file__).resolve().parents if (p / "sample_data").is_dir()),
    Path(__file__).resolve().parents[3],
)
SCENARIO_FILE = ROOT / "sample_data" / "scenarios" / "transactions.json"
GENERATED_FILE = ROOT / "sample_data" / "generated" / "scenario_hashes.json"
CLIENT_FILE = ROOT / "sample_data" / "client_registry.json"
LEDGER_FILE = ROOT / "sample_data" / "ledger_context.json"
RUNTIME_FILE = ROOT / "sample_data" / "generated" / "runtime_records.json"
# Off-ledger enterprise warehouse history (generated background transactions).
# Optional: only present after running generate_enterprise_dataset. Read with
# each transaction's real datetime so it lands correctly in the history window.
WAREHOUSE_HISTORY_FILE = ROOT / "sample_data" / "generated" / "warehouse_history.jsonl"


def _load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _load_jsonl(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    rows: List[Dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except Exception:
                continue
    return rows


def _scenario_map() -> Dict[str, Dict[str, Any]]:
    return {entry["hash"]: entry for entry in _load_json(SCENARIO_FILE, [])}


def _generated_items() -> List[Dict[str, Any]]:
    return _load_json(GENERATED_FILE, {"items": []}).get("items", [])


def _parse_iso(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except Exception:
        return None
    # Normalise to naive UTC so downstream comparisons never mix
    # offset-aware and offset-naive datetimes (the window bounds are naive).
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


# ---------------------------------------------------------------------------
# Resolve a transaction (on-chain lookup) -> (scenario, context, onchain_payload)
# ---------------------------------------------------------------------------
def resolve_transaction(query_hash: str) -> Optional[Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any]]]:
    if db.is_enabled():
        found = _resolve_transaction_pg(query_hash)
        if found:
            return found
    return _resolve_transaction_files(query_hash)


def _resolve_transaction_files(query_hash: str) -> Optional[Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any]]]:
    scenarios = _scenario_map()
    if query_hash in scenarios:
        return (
            scenarios[query_hash],
            {"lookup_type": "scenario_id", "scenario_hash": query_hash, "onchain_hash": None, "source": "scenario_file"},
            {},
        )
    for item in _generated_items():
        if item.get("onchain_hash") == query_hash:
            scenario = scenarios.get(item.get("scenario_hash"))
            if not scenario:
                return None
            return (
                scenario,
                {
                    "lookup_type": "onchain_hash",
                    "scenario_hash": item.get("scenario_hash"),
                    "onchain_hash": query_hash,
                    "block_number": item.get("block_number"),
                    "source": "scenario_file",
                },
                {},
            )
    return None


def _resolve_transaction_pg(query_hash: str) -> Optional[Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any]]]:
    try:
        with db.get_connection() as conn:
            with db.dict_cursor(conn) as cur:
                cur.execute(
                    """
                    SELECT o.tx_hash, o.scenario_hash, o.block_number, o.block_timestamp,
                           o.from_addr, o.to_addr, o.value_wei, o.receipt_status, o.raw_payload,
                           s.client_id, s.amount, s.hour_of_day, s.pattern, s.function_name,
                           s.event_time
                    FROM raw.onchain_transactions o
                    LEFT JOIN stage.transactions s ON s.tx_hash = o.tx_hash
                    WHERE o.tx_hash = %s OR o.scenario_hash = %s
                    LIMIT 1
                    """,
                    (query_hash, query_hash),
                )
                row = cur.fetchone()
                if not row:
                    return None
                row = dict(row)
    except Exception:
        return None

    # The warehouse `stage.transactions` table only persists a subset of the
    # scenario fields (amount/hour/pattern). Rule-facing signals the base rules
    # depend on - oracle_status (R-05), mint_status (R-08), duplicate_po (R-07) -
    # plus display fields (summary, settlement_reference, addresses, timestamps)
    # are NOT stored there. Recover them from the authoritative scenario file so
    # the deterministic rules and UI behave identically in file and Postgres
    # modes. DB values (canonical hashes, block number, pattern) win on overlay.
    scenario_hash = row.get("scenario_hash") or row.get("tx_hash")
    file_scenario = _scenario_map().get(scenario_hash) or _scenario_map().get(row.get("tx_hash"))
    scenario: Dict[str, Any] = dict(file_scenario) if file_scenario else {}
    scenario.update(
        {
            "hash": scenario_hash,
            "client_id": row.get("client_id") or scenario.get("client_id"),
            "hour": int(row.get("hour_of_day") or scenario.get("hour") or 12),
            "amount": float(row.get("amount") or scenario.get("amount") or 0),
            "pattern": row.get("pattern") or scenario.get("pattern") or "routine",
        }
    )
    context = {
        "lookup_type": "onchain_db",
        "scenario_hash": row.get("scenario_hash"),
        "onchain_hash": row.get("tx_hash"),
        "block_number": row.get("block_number"),
        "source": "postgres",
    }
    onchain_payload = row.get("raw_payload") or {}
    if isinstance(onchain_payload, str):
        try:
            onchain_payload = json.loads(onchain_payload)
        except Exception:
            onchain_payload = {}
    return scenario, context, onchain_payload


# ---------------------------------------------------------------------------
# Customer (off-chain) lookup
# ---------------------------------------------------------------------------
def get_customer(client_id: Optional[str]) -> Dict[str, Any]:
    if not client_id:
        return {}
    if db.is_enabled():
        row = _get_customer_pg(client_id)
        if row:
            return row
    clients = {entry["client_id"]: entry for entry in _load_json(CLIENT_FILE, [])}
    return clients.get(client_id, {})


def _get_customer_pg(client_id: str) -> Optional[Dict[str, Any]]:
    try:
        with db.get_connection() as conn:
            with db.dict_cursor(conn) as cur:
                cur.execute(
                    """
                    SELECT client_id, name_enc, kyc_status, account_type, balance, daily_limit,
                           expected_window_start, expected_window_end
                    FROM raw.offchain_customers WHERE client_id = %s
                    """,
                    (client_id,),
                )
                row = cur.fetchone()
                if not row:
                    return None
                row = dict(row)
    except Exception:
        return None

    return {
        "client_id": row.get("client_id"),
        "name": crypto.decrypt_field(row.get("name_enc")),
        "kyc_status": row.get("kyc_status"),
        "account_type": row.get("account_type"),
        "balance": float(row.get("balance") or 0),
        "daily_limit": float(row.get("daily_limit") or 0),
        "expected_window_start": row.get("expected_window_start"),
        "expected_window_end": row.get("expected_window_end"),
    }


# ---------------------------------------------------------------------------
# Ledger (off-chain vs on-chain) for reconciliation
# ---------------------------------------------------------------------------
def get_ledger(client_id: Optional[str]) -> Dict[str, Any]:
    if db.is_enabled() and client_id:
        row = _get_ledger_pg(client_id)
        if row:
            return row
    return _load_json(LEDGER_FILE, {})


def _get_ledger_pg(client_id: str) -> Optional[Dict[str, Any]]:
    try:
        with db.get_connection() as conn:
            with db.dict_cursor(conn) as cur:
                cur.execute(
                    """
                    SELECT asset, off_chain_balance, on_chain_balance, recon_delta, reconciled
                    FROM raw.offchain_ledger WHERE client_id = %s
                    ORDER BY snapshot_time DESC LIMIT 1
                    """,
                    (client_id,),
                )
                row = cur.fetchone()
                if not row:
                    return None
                row = dict(row)
    except Exception:
        return None
    return {
        "asset": row.get("asset"),
        "off_chain_total": float(row.get("off_chain_balance") or 0),
        "on_chain_total": float(row.get("on_chain_balance") or 0),
        "recon_delta": float(row.get("recon_delta") or 0),
        "reconciled": bool(row.get("reconciled")),
    }


# ---------------------------------------------------------------------------
# Customer history window (from warehouse, not chain)
# ---------------------------------------------------------------------------
def get_customer_history(
    client_id: str,
    start_dt: datetime,
    end_dt: datetime,
    exclude_hashes: set,
) -> List[Dict[str, Any]]:
    if db.is_enabled():
        rows = _get_history_pg(client_id, start_dt, end_dt, exclude_hashes)
        if rows is not None:
            # The Postgres serving layer only holds curated (previously scored)
            # transactions. The enterprise off-ledger warehouse history lives in
            # a file and is the customer's realistic background activity that the
            # contextual rules (cycling / recon-break / duplicate-PO) and the
            # Transactions tab depend on. Merge it in so DB mode sees the same
            # rich history as file mode. Dedupe by hash, PG rows win.
            seen = {str(r.get("hash")) for r in rows}
            for extra in _warehouse_history_rows(client_id, exclude_hashes, start_dt, end_dt):
                if str(extra.get("hash")) not in seen:
                    rows.append(extra)
                    seen.add(str(extra.get("hash")))
            return rows
    return _get_history_files(client_id, exclude_hashes, start_dt, end_dt)


def _get_history_pg(
    client_id: str,
    start_dt: datetime,
    end_dt: datetime,
    exclude_hashes: set,
) -> Optional[List[Dict[str, Any]]]:
    try:
        with db.get_connection() as conn:
            with db.dict_cursor(conn) as cur:
                cur.execute(
                    """
                    SELECT ti.tx_hash, ti.amount, ti.risk_score,
                           COALESCE(ti.event_time, ti.created_at) AS event_time,
                           s.hour_of_day, s.pattern,
                           EXISTS (
                               SELECT 1 FROM curated.rule_evaluations re
                               WHERE re.tx_hash = ti.tx_hash AND re.rule_code = 'R-07'
                           ) AS duplicate_po
                    FROM curated.transaction_intelligence ti
                    LEFT JOIN stage.transactions s ON s.tx_hash = ti.tx_hash
                    WHERE ti.client_id = %s
                      AND COALESCE(ti.event_time, ti.created_at) BETWEEN %s AND %s
                    """,
                    (client_id, start_dt, end_dt),
                )
                rows = [dict(r) for r in cur.fetchall()]
    except Exception:
        return None

    out: List[Dict[str, Any]] = []
    for r in rows:
        if str(r.get("tx_hash")) in exclude_hashes:
            continue
        out.append(
            {
                "hash": r.get("tx_hash"),
                "amount": float(r.get("amount") or 0),
                "hour": int(r.get("hour_of_day") or 12),
                "pattern": r.get("pattern") or "routine",
                "duplicate_po": bool(r.get("duplicate_po")),
                "risk_score": int(r.get("risk_score") or 0),
                "event_time": r.get("event_time"),
            }
        )
    return out


def _fallback_ts(offset: int) -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=offset)


def _as_naive(value: datetime) -> datetime:
    """Drop tzinfo (converting to UTC first) so naive/aware datetimes compare."""
    if value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def _warehouse_history_rows(
    client_id: str,
    exclude_hashes: set,
    start_dt: datetime,
    end_dt: datetime,
) -> List[Dict[str, Any]]:
    """Windowed rows from the off-ledger enterprise warehouse history file.

    Each entry carries its own datetime so windowing is accurate. Shared by the
    file-mode history path and the Postgres merge so both modes surface the same
    realistic background activity behind the contextual rules.
    """
    start_dt = _as_naive(start_dt)
    end_dt = _as_naive(end_dt)
    rows: List[Dict[str, Any]] = []
    for entry in _load_jsonl(WAREHOUSE_HISTORY_FILE):
        if entry.get("client_id") != client_id:
            continue
        h = str(entry.get("hash", ""))
        if not h or h in exclude_hashes:
            continue
        event_time = _parse_iso(entry.get("datetime"))
        if not isinstance(event_time, datetime):
            continue
        if not (start_dt <= event_time <= end_dt):
            continue
        rows.append(
            {
                "hash": h,
                "amount": float(entry.get("amount", 0) or 0),
                "hour": int(entry.get("hour", 12) or 12),
                "pattern": entry.get("pattern", "routine"),
                "duplicate_po": bool(entry.get("duplicate_po", False)),
                "risk_score": int(entry.get("risk_score", 0) or 0),
                "event_time": event_time,
            }
        )
    return rows


def _get_history_files(
    client_id: str,
    exclude_hashes: set,
    start_dt: datetime,
    end_dt: datetime,
) -> List[Dict[str, Any]]:
    start_dt = _as_naive(start_dt)
    end_dt = _as_naive(end_dt)
    rows: Dict[str, Dict[str, Any]] = {}

    for idx, scenario in enumerate(_load_json(SCENARIO_FILE, [])):
        if scenario.get("client_id") != client_id:
            continue
        h = str(scenario.get("hash", ""))
        if h in exclude_hashes:
            continue
        rows[h] = {
            "hash": h,
            "amount": float(scenario.get("amount", 0) or 0),
            "hour": int(scenario.get("hour", 12) or 12),
            "pattern": scenario.get("pattern", "routine"),
            "duplicate_po": bool(scenario.get("duplicate_po", False)),
            "risk_score": 0,
            "event_time": _fallback_ts(idx + 1),
        }

    runtime = _load_json(RUNTIME_FILE, {"transactions": {}}).get("transactions", {})
    for tx_hash, payload in runtime.items():
        decoded = payload.get("decoded", {}) if isinstance(payload, dict) else {}
        if decoded.get("client_id") != client_id:
            continue
        if tx_hash in exclude_hashes or decoded.get("scenario_hash") in exclude_hashes:
            continue
        rows[tx_hash] = {
            "hash": tx_hash,
            "amount": float(decoded.get("amount", 0) or 0),
            "hour": int(decoded.get("hour", 12) or 12),
            "pattern": decoded.get("pattern", "routine"),
            "duplicate_po": bool(decoded.get("duplicate_po", False)),
            "risk_score": int(payload.get("risk_score", 0) or 0),
            "event_time": _parse_iso(decoded.get("datetime")) or _fallback_ts(len(rows) + 1),
        }

    # Off-ledger enterprise warehouse background history (generated, optional).
    # Each row carries its own datetime, so windowing is accurate.
    for entry in _warehouse_history_rows(client_id, exclude_hashes, start_dt, end_dt):
        h = str(entry.get("hash", ""))
        if h and h not in rows:
            rows[h] = entry

    result: List[Dict[str, Any]] = []
    for row in rows.values():
        et = row.get("event_time")
        if isinstance(et, datetime) and start_dt <= et <= end_dt:
            result.append(row)
    return result


# ---------------------------------------------------------------------------
# Ingestion writes (off-chain customer + ledger + customer risk)
# ---------------------------------------------------------------------------
def upsert_offchain_customer(customer: Dict[str, Any], ingestion_id: str) -> None:
    if not db.is_enabled():
        return
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO raw.offchain_customers
                    (client_id, name_enc, kyc_status, account_type, balance, daily_limit,
                     expected_window_start, expected_window_end, ingestion_id, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, now())
                ON CONFLICT (client_id) DO UPDATE SET
                    name_enc = EXCLUDED.name_enc,
                    kyc_status = EXCLUDED.kyc_status,
                    account_type = EXCLUDED.account_type,
                    balance = EXCLUDED.balance,
                    daily_limit = EXCLUDED.daily_limit,
                    expected_window_start = EXCLUDED.expected_window_start,
                    expected_window_end = EXCLUDED.expected_window_end,
                    ingestion_id = EXCLUDED.ingestion_id,
                    updated_at = now()
                """,
                (
                    customer.get("client_id"),
                    crypto.encrypt_field(customer.get("name")),
                    customer.get("kyc_status", "verified"),
                    customer.get("account_type", "corporate"),
                    customer.get("balance"),
                    customer.get("daily_limit"),
                    customer.get("expected_window_start"),
                    customer.get("expected_window_end"),
                    ingestion_id,
                ),
            )


def insert_offchain_ledger(client_id: str, ledger: Dict[str, Any], ingestion_id: str) -> None:
    if not db.is_enabled():
        return
    off_chain = float(ledger.get("off_chain_total", 0) or 0)
    on_chain = float(ledger.get("on_chain_total", 0) or 0)
    delta = round(off_chain - on_chain, 2)
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO raw.offchain_ledger
                    (client_id, asset, off_chain_balance, on_chain_balance, recon_delta, reconciled, ingestion_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    client_id,
                    ledger.get("asset"),
                    off_chain,
                    on_chain,
                    delta,
                    bool(ledger.get("reconciled", delta == 0)),
                    ingestion_id,
                ),
            )


def insert_customer_risk(client_id: str, risk: Dict[str, Any], features: Dict[str, Any]) -> None:
    if not db.is_enabled():
        return
    score = risk.get("score", risk.get("customer_risk_score"))
    level = risk.get("level", risk.get("customer_risk_level"))
    with db.get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO curated.customer_risk
                    (client_id, window_start, window_end, window_days,
                     customer_risk_score, customer_risk_level, features)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    client_id,
                    features.get("window_start"),
                    features.get("window_end"),
                    features.get("window_days"),
                    score,
                    level,
                    json.dumps(features),
                ),
            )
