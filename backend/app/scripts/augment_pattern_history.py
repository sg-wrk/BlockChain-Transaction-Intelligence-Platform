"""Give every pattern-triggering scenario a rich, recent warehouse history.

Why: the contextual rules that fire off a customer's history window - R-03
(cycling), R-04 (reconciliation break) and R-07 (duplicate purchase-order) -
are only convincing when the customer actually has several matching prior
transactions in the last 30 days. The base enterprise dataset does not
guarantee that in-window coverage for the curated on-chain scenarios, so a
recon-break / cycling / duplicate-PO transaction can look isolated.

This script finds each investigatable scenario in
``sample_data/scenarios/transactions.json`` whose pattern (or duplicate-PO
flag) drives a history-window rule and appends 7-10 realistic background
transactions of the SAME kind for that customer, dated within the last ~28
days so they land inside the default history window.

Idempotent: rows written here are tagged ``"augmented": true``. Re-running
removes the previous augmented rows and regenerates a fresh, in-window set, so
the file never accumulates duplicates or drifts out of the window.

Run (inside the backend container or on the host):
    python -m app.scripts.augment_pattern_history
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List

_SCRIPT_PATH = Path(__file__).resolve()
_ROOT_CANDIDATES = [_SCRIPT_PATH.parents[2], _SCRIPT_PATH.parents[3]]
ROOT = next(
    (candidate for candidate in _ROOT_CANDIDATES if (candidate / "sample_data").exists()),
    _SCRIPT_PATH.parents[3],
)
SCENARIO_FILE = ROOT / "sample_data" / "scenarios" / "transactions.json"
HISTORY_FILE = ROOT / "sample_data" / "generated" / "warehouse_history.jsonl"

TOKEN = "GBPT"
# How many background transactions to add per pattern-triggering customer.
PER_CUSTOMER = 8
# Spread the generated history across roughly the last month, but keep it just
# inside the 30-day window so the rules and Transactions tab pick it up.
MIN_DAYS_AGO = 2
MAX_DAYS_AGO = 27

# Patterns whose contextual rule reads the history window.
_HISTORY_PATTERNS = {"cycling", "recon_break"}

_TX_TYPE_BY_PATTERN = {
    "cycling": "Intercompany Transfer",
    "recon_break": "Merchant Settlement",
    "duplicate_po": "Supplier Payment",
}
_RAIL_BY_PATTERN = {
    "cycling": "SEPA Credit Transfer",
    "recon_break": "Standing Order",
    "duplicate_po": "Bacs Credit",
}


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


def _h256(*parts: Any) -> str:
    digest = hashlib.sha3_256("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()
    return "0x" + digest


def _kind_for(scenario: Dict[str, Any]) -> str | None:
    """Return the history-window rule kind this scenario drives, or None."""
    if bool(scenario.get("duplicate_po", False)):
        return "duplicate_po"
    pattern = scenario.get("pattern")
    if pattern in _HISTORY_PATTERNS:
        return pattern
    return None


def _deterministic_amount(base: float, client_id: str, idx: int) -> float:
    # Vary the base amount ±20% deterministically so history looks organic.
    seed = int(hashlib.sha256(f"{client_id}:{idx}".encode()).hexdigest(), 16)
    factor = 0.8 + (seed % 41) / 100.0  # 0.80 .. 1.20
    return round(max(base, 1000.0) * factor, 2)


def _build_rows(anchor: datetime) -> List[Dict[str, Any]]:
    scenarios: List[Dict[str, Any]] = _load_json(SCENARIO_FILE, [])

    # One representative (client_id, kind) per affected customer. If a customer
    # has several pattern scenarios, the first wins - the generated history is
    # keyed on the customer, not the individual transaction.
    targets: Dict[str, Dict[str, Any]] = {}
    for scenario in scenarios:
        kind = _kind_for(scenario)
        if not kind:
            continue
        client_id = scenario.get("client_id")
        if not client_id or client_id in targets:
            continue
        targets[client_id] = {"kind": kind, "base_amount": float(scenario.get("amount", 0) or 0)}

    rows: List[Dict[str, Any]] = []
    span = MAX_DAYS_AGO - MIN_DAYS_AGO
    for client_id, meta in sorted(targets.items()):
        kind = meta["kind"]
        pattern = "routine" if kind == "duplicate_po" else kind
        duplicate_po = kind == "duplicate_po"
        for idx in range(PER_CUSTOMER):
            # Even spread across the window (oldest first).
            days_ago = MAX_DAYS_AGO - int(round(idx * span / max(PER_CUSTOMER - 1, 1)))
            hour = 9 + (idx * 2) % 8  # 9..15, inside a normal business window
            when = (anchor - timedelta(days=days_ago)).replace(
                hour=hour, minute=(idx * 7) % 60, second=0, microsecond=0
            )
            amount = _deterministic_amount(meta["base_amount"], client_id, idx)
            tx_hash = _h256("augmented", client_id, kind, idx, when.date().isoformat())
            row = {
                "hash": tx_hash,
                "client_id": client_id,
                "amount": amount,
                "hour": hour,
                "pattern": pattern,
                "duplicate_po": duplicate_po,
                "risk_score": 45 if pattern in _HISTORY_PATTERNS else 30,
                "datetime": when.isoformat(),
                "transaction_type": _TX_TYPE_BY_PATTERN[kind],
                "payment_rail": _RAIL_BY_PATTERN[kind],
                "token": TOKEN,
                "source": "warehouse_history",
                "generated": True,
                "augmented": True,
            }
            if duplicate_po:
                # Shared PO reference so the duplicate-PO signal is coherent.
                row["reference_id"] = f"PO-{client_id.upper()}-DUP-2026"
            rows.append(row)
    return rows


def augment() -> Dict[str, Any]:
    anchor = datetime.now(timezone.utc)
    existing = _load_jsonl(HISTORY_FILE)
    # Drop any rows from a previous augmentation so we stay idempotent + in-window.
    kept = [row for row in existing if not row.get("augmented")]
    new_rows = _build_rows(anchor)

    HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    with HISTORY_FILE.open("w", encoding="utf-8") as handle:
        for row in kept:
            handle.write(json.dumps(row) + "\n")
        for row in new_rows:
            handle.write(json.dumps(row) + "\n")

    customers = sorted({row["client_id"] for row in new_rows})
    return {
        "kept_existing": len(kept),
        "augmented_added": len(new_rows),
        "customers": customers,
        "per_customer": PER_CUSTOMER,
        "file": str(HISTORY_FILE),
    }


def main() -> None:
    outcome = augment()
    print("Pattern history augmentation complete")
    print(json.dumps(outcome, indent=2))


if __name__ == "__main__":
    main()
