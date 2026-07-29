"""Seed the Hyperledger Fabric ledger with customer wallets + sample transactions.

One command for you to run:  python -m app.scripts.seed_fabric

It reads the same sample_data files the rest of the app uses, creates a wallet
per customer and a transaction per scenario on the ledger via the gateway, then
writes sample_data/generated/scenario_hashes.json mapping each scenario to its
committed ledger transaction id (used later for on-chain-hash lookups).
"""

import json
import time
from pathlib import Path
from typing import Any, Dict, List

import httpx

from app.core.fabric_adapter import FabricAdapter

_SCRIPT_PATH = Path(__file__).resolve()
_ROOT_CANDIDATES = [_SCRIPT_PATH.parents[2], _SCRIPT_PATH.parents[3]]
ROOT = next((candidate for candidate in _ROOT_CANDIDATES if (candidate / "sample_data").exists()), _SCRIPT_PATH.parents[3])
SCENARIO_FILE = ROOT / "sample_data" / "scenarios" / "transactions.json"
CLIENT_FILE = ROOT / "sample_data" / "client_registry.json"
GENERATED_FILE = ROOT / "sample_data" / "generated" / "scenario_hashes.json"


def _load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _is_already_exists(exc: httpx.HTTPStatusError) -> bool:
    """True when a gateway 503 is really a 'record already exists' from chaincode."""
    if exc.response is None or exc.response.status_code != 503:
        return False
    try:
        body = exc.response.json()
    except Exception:
        body = {}
    message = f"{body.get('error', '')} {body.get('details', '')}".lower()
    return "already exists" in message


def seed() -> Dict[str, Any]:
    # This script is an explicit Fabric-write operation, so force the adapter
    # on even when the app default (FABRIC_ENABLED) is off.
    adapter = FabricAdapter(enabled=True)

    health = adapter.health()
    if not health.get("connected"):
        raise RuntimeError(
            "Fabric gateway is not connected. Bring the network + gateway up first "
            f"(gateway health: {health})."
        )

    clients: List[Dict[str, Any]] = _load_json(CLIENT_FILE, [])
    scenarios: List[Dict[str, Any]] = _load_json(SCENARIO_FILE, [])

    # --- Wallets -------------------------------------------------------
    wallet_count = 0
    for client in clients:
        adapter.create_wallet(
            {
                "clientId": client.get("client_id"),
                "name": client.get("name", ""),
                "balance": client.get("balance", 0),
                "dailyLimit": client.get("daily_limit", 0),
                "windowStart": client.get("expected_window_start", 9),
                "windowEnd": client.get("expected_window_end", 17),
            }
        )
        wallet_count += 1

    # --- Transactions --------------------------------------------------
    # Idempotent: CreateTransaction rejects duplicates (chaincode throws
    # "already exists" -> gateway 503). Re-seeding is a normal operation, so
    # treat an existing record as success and read it back from the ledger.
    items: List[Dict[str, Any]] = []
    for scenario in scenarios:
        payload = {
            "txId": scenario["hash"],
            "scenario_hash": scenario["hash"],
            "client_id": scenario.get("client_id"),
            "amount": scenario.get("amount", 0),
            "hour": scenario.get("hour", 12),
            "pattern": scenario.get("pattern", "routine"),
            "oracle_status": scenario.get("oracle_status", "approved"),
            "mint_status": scenario.get("mint_status", "ok"),
            "duplicate_po": scenario.get("duplicate_po", False),
            "summary": scenario.get("summary", ""),
        }
        try:
            record = adapter.create_transaction(payload)
        except httpx.HTTPStatusError as exc:
            if not _is_already_exists(exc):
                raise
            # Already on the ledger from a prior seed; read the committed record.
            existing = adapter.fetch_onchain(scenario["hash"])
            record = existing.get("transaction", {}) if existing else {}
        items.append(
            {
                "scenario_hash": scenario["hash"],
                "scenario_summary": scenario.get("summary", ""),
                "onchain_hash": record.get("ledgerTxId") or scenario["hash"],
                "ledger_tx_id": record.get("ledgerTxId"),
                "client_id": scenario.get("client_id"),
                "status": 1,
            }
        )

    output = {
        "generated_at": int(time.time()),
        "ledger": "hyperledger-fabric",
        "gateway_url": adapter.gateway_url,
        "wallets": wallet_count,
        "count": len(items),
        "items": items,
    }

    GENERATED_FILE.parent.mkdir(parents=True, exist_ok=True)
    with GENERATED_FILE.open("w", encoding="utf-8") as handle:
        json.dump(output, handle, indent=2)

    return output


def main() -> None:
    output = seed()
    print("Fabric seed complete")
    print(f"Wallets created : {output['wallets']}")
    print(f"Transactions    : {output['count']}")
    for item in output["items"]:
        print(f"{item['scenario_hash']} -> {item['onchain_hash']}")


if __name__ == "__main__":
    main()
