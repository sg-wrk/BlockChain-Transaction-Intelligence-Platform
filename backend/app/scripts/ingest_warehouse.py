"""Ingest seed data into the Postgres warehouse.

Simulates the bank's ingestion job: read the raw on-chain events + off-chain
customer/ledger context once, land them in the warehouse, run the rule engine,
and precompute rolling customer risk. After this runs, lookups and history read
from the warehouse instead of re-reading files or hitting the chain each time.

Usage (inside the backend container):
    python -m app.scripts.ingest_warehouse
"""

import json
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core import db, warehouse, warehouse_repo
from app.core.fabric_adapter import FabricAdapter
from app.core.enricher import Enricher
from app.core.history_builder_engine import build_history_context_from_records, build_merged_transaction_history
from app.core.pipeline import IntelligencePipeline
from app.core.rule_engine import RuleEngine

_SCRIPT_PATH = Path(__file__).resolve()
# In the container the app is copied to /app/app (sample_data at /app/sample_data
# -> parents[2]); on the host the repo root is parents[3]. Pick whichever
# actually contains sample_data so ingestion works in both layouts.
_ROOT_CANDIDATES = [_SCRIPT_PATH.parents[2], _SCRIPT_PATH.parents[3]]
ROOT = next((candidate for candidate in _ROOT_CANDIDATES if (candidate / "sample_data").exists()), _SCRIPT_PATH.parents[3])
SCENARIO_FILE = ROOT / "sample_data" / "scenarios" / "transactions.json"
CLIENT_FILE = ROOT / "sample_data" / "client_registry.json"
LEDGER_FILE = ROOT / "sample_data" / "ledger_context.json"

# Ingest low-signal / routine transactions first so that contextual rules for
# later (cycling / recon-break) transactions can see prior history in the DB.
_PATTERN_ORDER = {"routine": 0, "cycling": 1, "recon_break": 2}


def _load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def ingest(
    adapter: Optional[FabricAdapter] = None,
    enricher: Optional[Enricher] = None,
    rule_engine: Optional[RuleEngine] = None,
) -> Dict[str, Any]:
    result: Dict[str, Any] = {"customers": 0, "ledger": 0, "transactions": 0, "customer_risk": 0}

    migration_status = db.run_migrations()
    result["migrations"] = migration_status
    result["warehouse_enabled"] = db.is_enabled()

    ingestion_id = uuid.uuid4().hex
    clients: List[Dict[str, Any]] = _load_json(CLIENT_FILE, [])
    ledger_context: Dict[str, Any] = _load_json(LEDGER_FILE, {})
    scenarios: List[Dict[str, Any]] = _load_json(SCENARIO_FILE, [])

    # --- Off-chain customer master + ledger snapshot -----------------------
    for client in clients:
        warehouse_repo.upsert_offchain_customer(client, ingestion_id)
        result["customers"] += 1
        warehouse_repo.insert_offchain_ledger(client.get("client_id"), ledger_context, ingestion_id)
        result["ledger"] += 1

    # --- On-chain transactions -> rule engine -> curated -------------------
    active_rule_engine = rule_engine or RuleEngine()
    pipeline = IntelligencePipeline(
        adapter or FabricAdapter(),
        enricher or Enricher(),
        active_rule_engine,
    )
    ordered = sorted(scenarios, key=lambda s: _PATTERN_ORDER.get(s.get("pattern", "routine"), 9))
    for scenario in ordered:
        investigation = pipeline.build(scenario["hash"])
        # Convert InvestigationContext to legacy dict for warehouse storage
        payload = investigation.to_dict_legacy()
        warehouse.write_insight_record(payload)
        result["transactions"] += 1

    # --- Rolling customer risk (per client, wide window) -------------------
    for client in clients:
        merged_records = build_merged_transaction_history(
            customer_id=client.get("client_id", ""),
            current_tx={"client_id": client.get("client_id")},
            history_days=365,
        )
        features = build_history_context_from_records(
            records=merged_records,
            current_tx={"client_id": client.get("client_id")},
            client=client,
            history_days=365,
        )
        customer_risk = active_rule_engine.calculate_customer_risk(features)
        warehouse_repo.insert_customer_risk(client.get("client_id"), customer_risk, features)
        result["customer_risk"] += 1

    return result


if __name__ == "__main__":
    outcome = ingest()
    print(json.dumps(outcome, indent=2, default=str))
