import json
from pathlib import Path
from typing import Any, Dict

from app.core import warehouse_repo

ROOT = next(
    (p for p in Path(__file__).resolve().parents if (p / "sample_data").is_dir()),
    Path(__file__).resolve().parents[3],
)
CLIENT_FILE = ROOT / "sample_data" / "client_registry.json"
ORACLE_FILE = ROOT / "sample_data" / "oracle_registry.json"
LEDGER_FILE = ROOT / "sample_data" / "ledger_context.json"


class Enricher:
    @staticmethod
    def _load_json(path: Path, default: Any) -> Any:
        if not path.exists():
            return default
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    def clients(self) -> Dict[str, Dict[str, Any]]:
        records = self._load_json(CLIENT_FILE, [])
        return {entry["client_id"]: entry for entry in records}

    def clients_by_wallet(self) -> Dict[str, Dict[str, Any]]:
        """Index the client registry by wallet address (lower-cased)."""
        records = self._load_json(CLIENT_FILE, [])
        return {
            (entry.get("wallet_address") or "").lower(): entry
            for entry in records
            if entry.get("wallet_address")
        }

    def enrich(self, decoded: Dict[str, Any]) -> Dict[str, Any]:
        client_id = decoded.get("client_id")
        wallet = (decoded.get("wallet") or decoded.get("from") or "").lower()

        # Off-chain customer + ledger come from the warehouse when ingested,
        # otherwise fall back to the sample_data seed files.
        client = warehouse_repo.get_customer(client_id) or self.clients().get(client_id, {})
        # Address-first enrichment: when the client_id does not resolve, map the
        # originating wallet address back to a known customer.
        if not client and wallet:
            client = self.clients_by_wallet().get(wallet, {})

        # Resolve the counterparty wallet to a known customer name when possible.
        counterparty_wallet = (decoded.get("counterparty") or "").lower()
        counterparty_name = None
        if counterparty_wallet:
            counterparty_client = self.clients_by_wallet().get(counterparty_wallet)
            if counterparty_client:
                counterparty_name = counterparty_client.get("name")

        ledger_context = warehouse_repo.get_ledger(client_id)
        oracle_registry = self._load_json(ORACLE_FILE, [])

        return {
            "client": client,
            "oracle_registry": oracle_registry,
            "ledger_context": ledger_context,
            "counterparty": {
                "wallet_address": decoded.get("counterparty"),
                "name": counterparty_name,
            },
            "expected_activity_window": {
                "start": client.get("expected_window_start"),
                "end": client.get("expected_window_end"),
            },
            "lookup": {
                "scenario_hash": decoded.get("scenario_hash"),
                "onchain_hash": decoded.get("onchain_hash"),
            },
        }

