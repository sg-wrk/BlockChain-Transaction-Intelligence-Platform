import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx

ROOT = next(
    (p for p in Path(__file__).resolve().parents if (p / "sample_data").is_dir()),
    Path(__file__).resolve().parents[3],
)
SCENARIO_FILE = ROOT / "sample_data" / "scenarios" / "transactions.json"
GENERATED_FILE = ROOT / "sample_data" / "generated" / "scenario_hashes.json"


class BlockchainAdapter:
    def __init__(self, rpc_url: Optional[str] = None) -> None:
        self.rpc_url = rpc_url or os.getenv("FABRIC_GATEWAY_URL", "http://fabric-gateway:3001")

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

    def resolve_hash(self, query_hash: str) -> Optional[Tuple[Dict[str, Any], Dict[str, Any]]]:
        scenario_map = self.scenarios()
        if query_hash in scenario_map:
            return scenario_map[query_hash], {
                "lookup_type": "scenario_id",
                "scenario_hash": query_hash,
                "onchain_hash": None,
            }

        for item in self.generated_mappings():
            if item.get("onchain_hash") == query_hash:
                scenario_hash = item.get("scenario_hash")
                scenario = scenario_map.get(scenario_hash)
                if not scenario:
                    return None
                return scenario, {
                    "lookup_type": "onchain_hash",
                    "scenario_hash": scenario_hash,
                    "onchain_hash": query_hash,
                    "block_number": item.get("block_number"),
                    "status": item.get("status"),
                    "from": item.get("from"),
                    "to": item.get("to"),
                }
        return None

    def fetch_onchain(self, tx_hash: str) -> Dict[str, Any]:
        if not tx_hash:
            return {}

        def _rpc(method: str, params: List[Any], request_id: int) -> Any:
            payload = {"jsonrpc": "2.0", "method": method, "params": params, "id": request_id}
            with httpx.Client(timeout=10.0) as client:
                response = client.post(self.rpc_url, json=payload)
                response.raise_for_status()
                body = response.json()
                return body.get("result")

        try:
            tx = _rpc("eth_getTransactionByHash", [tx_hash], 1)
            receipt = _rpc("eth_getTransactionReceipt", [tx_hash], 2)
            block = None
            if tx and tx.get("blockNumber"):
                block = _rpc("eth_getBlockByNumber", [tx["blockNumber"], False], 3)

            return {"transaction": tx, "receipt": receipt, "block": block}
        except Exception:
            return {}
