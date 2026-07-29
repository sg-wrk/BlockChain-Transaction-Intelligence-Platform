"""Hyperledger Fabric ledger adapter.

Talks to the Fabric Gateway REST facade (see infrastructure/fabric/gateway)
over plain HTTP. If the gateway is unreachable (e.g. running the app on the
host without the Fabric network up), every method degrades gracefully so the
demo still works off the sample_data seed files.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

from app.config import settings


class FabricUnavailableError(Exception):
    """Raised when the Fabric gateway/network is unreachable, times out, or
    returns a non-404 error while Fabric is the authoritative source."""


class FabricTransactionNotFoundError(Exception):
    """Raised when the ledger has no committed record for a transaction id
    while Fabric is the authoritative source."""


ROOT = next(
    (p for p in Path(__file__).resolve().parents if (p / "sample_data").is_dir()),
    Path(__file__).resolve().parents[3],
)
SCENARIO_FILE = ROOT / "sample_data" / "scenarios" / "transactions.json"
GENERATED_FILE = ROOT / "sample_data" / "generated" / "scenario_hashes.json"


class FabricAdapter:
    def __init__(
        self,
        gateway_url: Optional[str] = None,
        enabled: Optional[bool] = None,
        timeout: Optional[float] = None,
    ) -> None:
        self.gateway_url = (gateway_url or settings.fabric_gateway_url).rstrip("/")
        # Toggle between live Hyperledger reads and pure seed-data fallback.
        self.enabled = settings.fabric_enabled if enabled is None else enabled
        # Short per-call timeout so an unreachable gateway fails fast.
        self.timeout = settings.fabric_timeout_seconds if timeout is None else timeout

    # ------------------------------------------------------------------
    # Local scenario metadata (unchanged; drives /api/anomalies + fallback)
    # ------------------------------------------------------------------
    @staticmethod
    def _read_json(path: Path, default: Any) -> Any:
        if not path.exists():
            return default
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    def scenarios(self) -> Dict[str, Dict[str, Any]]:
        records = self._read_json(SCENARIO_FILE, [])
        return {entry["hash"]: entry for entry in records}

    def generated_mappings(self) -> List[Dict[str, Any]]:
        payload = self._read_json(GENERATED_FILE, {"items": []})
        return payload.get("items", [])

    # ------------------------------------------------------------------
    # Ledger reads/writes via the Fabric Gateway REST facade
    # ------------------------------------------------------------------
    def health(self) -> Dict[str, Any]:
        if not self.enabled:
            return {"status": "disabled", "connected": False, "source": "fallback"}
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.get(f"{self.gateway_url}/health")
                response.raise_for_status()
                return response.json()
        except Exception as exc:
            return {"status": "unreachable", "connected": False, "error": str(exc)}

    def fetch_onchain(self, tx_id: str) -> Dict[str, Any]:
        """Read a committed transaction record from the ledger.

        Returns a Fabric-native record dict, or {} when Fabric is disabled, the
        id is empty, or the gateway/network is unavailable/times out (the
        pipeline treats {} as "no backfill" and uses seed data instead).
        """
        if not self.enabled or not tx_id:
            return {}
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.get(f"{self.gateway_url}/transactions/{tx_id}")
                if response.status_code != 200:
                    return {}
                return {"transaction": response.json()}
        except Exception:
            return {}

    def fetch_onchain_strict(self, tx_id: str) -> Dict[str, Any]:
        """Read a committed transaction record from the ledger, enforcing that
        Fabric is authoritative (no silent seed fallback).

        Unlike ``fetch_onchain`` this never returns ``{}`` to paper over a
        problem. It raises:
        - ``FabricTransactionNotFoundError`` when the id is empty or the ledger
          returns 404 (no committed record), and
        - ``FabricUnavailableError`` when the gateway/network is unreachable,
          times out, or returns any other non-200 status.
        """
        if not tx_id:
            raise FabricTransactionNotFoundError("empty transaction id")
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.get(f"{self.gateway_url}/transactions/{tx_id}")
        except Exception as exc:
            raise FabricUnavailableError(str(exc)) from exc
        if response.status_code == 200:
            return {"transaction": response.json()}
        # The gateway maps every chaincode error to HTTP 503, so inspect the
        # response body to tell a genuine "record not on the ledger" (the
        # chaincode raises "Transaction <id> does not exist") apart from a real
        # gateway/network outage.
        message = ""
        try:
            body = response.json()
            message = str(body.get("error") or body.get("details") or "")
        except Exception:
            message = response.text or ""
        lowered = message.lower()
        if (
            response.status_code == 404
            or "does not exist" in lowered
            or "not found" in lowered
        ):
            raise FabricTransactionNotFoundError(tx_id)
        raise FabricUnavailableError(
            f"gateway returned HTTP {response.status_code}: {message or 'unknown error'}"
        )

    def create_wallet(self, wallet: Dict[str, Any]) -> Dict[str, Any]:
        with httpx.Client(timeout=30.0) as client:
            response = client.post(f"{self.gateway_url}/wallets", json=wallet)
            response.raise_for_status()
            return response.json()

    def create_transaction(self, transaction: Dict[str, Any]) -> Dict[str, Any]:
        with httpx.Client(timeout=30.0) as client:
            response = client.post(f"{self.gateway_url}/transactions", json=transaction)
            response.raise_for_status()
            return response.json()
