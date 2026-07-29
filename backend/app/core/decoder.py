from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple


# Minimal on-chain ABI for the Digital Passbook / GBPT token contract. Maps the
# 4-byte function selector (method_id) to a human-readable method name and its
# typed parameters, so raw calldata can be decoded deterministically without an
# LLM. This is what makes the decode step auditable/reproducible.
ABI_BY_SELECTOR: Dict[str, Dict[str, Any]] = {
    "0xb6b55f25": {
        "name": "deposit",
        "signature": "deposit(uint256)",
        "inputs": [("amount", "uint256")],
    },
    "0x2e1a7d4d": {
        "name": "withdraw",
        "signature": "withdraw(uint256)",
        "inputs": [("amount", "uint256")],
    },
    "0xa9059cbb": {
        "name": "transfer",
        "signature": "transfer(address,uint256)",
        "inputs": [("to", "address"), ("amount", "uint256")],
    },
}

# Legacy fallback: infer a method name from the scenario pattern when raw
# calldata is not available (keeps older seed files without ABI fields working).
FUNCTION_BY_PATTERN = {
    "routine": "transfer",
    "cycling": "multi_transfer_sequence",
    "recon_break": "ledger_reconciliation_event",
}

TOKEN_DECIMALS = 18


def _strip_hex(value: Optional[str]) -> str:
    value = value or ""
    return value[2:] if value.startswith(("0x", "0X")) else value


def _decode_word(word: str, solidity_type: str) -> Any:
    """Decode a single 32-byte ABI word according to its Solidity type."""
    if solidity_type == "address":
        return "0x" + word[-40:]
    if solidity_type.startswith("uint") or solidity_type.startswith("int"):
        return int(word or "0", 16)
    return "0x" + word


def decode_calldata(input_hex: Optional[str]) -> Dict[str, Any]:
    """Deterministically decode EVM calldata into a method plus typed params.

    Returns a dict with ``method``, ``signature``, ``method_id``, ``params`` and
    ``raw_amount`` (integer token amount in base units) when the selector is
    known. Returns an empty dict when there is no usable calldata.
    """
    data = _strip_hex(input_hex).lower()
    if len(data) < 8:
        return {}

    selector = "0x" + data[:8]
    abi = ABI_BY_SELECTOR.get(selector)
    if not abi:
        # Unknown selector: still surface the method_id for traceability.
        return {"method_id": selector}

    body = data[8:]
    words: List[str] = [body[i : i + 64] for i in range(0, len(body), 64)]
    params: Dict[str, Any] = {}
    inputs: List[Tuple[str, str]] = abi["inputs"]
    for index, (param_name, param_type) in enumerate(inputs):
        if index >= len(words):
            break
        params[param_name] = _decode_word(words[index], param_type)

    return {
        "method": abi["name"],
        "signature": abi["signature"],
        "method_id": selector,
        "params": params,
        "raw_amount": params.get("amount"),
    }


def _amount_from_wei(value_hex: Optional[str]) -> Optional[float]:
    if not value_hex:
        return None
    try:
        return int(value_hex, 16) / (10 ** TOKEN_DECIMALS)
    except (ValueError, TypeError):
        return None


def _iso_from_hex_timestamp(ts_hex: Optional[str]) -> Optional[str]:
    if not ts_hex:
        return None
    try:
        ts = int(ts_hex, 16)
        return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()
    except (ValueError, TypeError, OSError):
        return None


def _hour_from_iso(dt_iso: Optional[str]) -> Optional[int]:
    if not dt_iso:
        return None
    try:
        parsed = datetime.fromisoformat(dt_iso)
        if parsed.tzinfo is not None:
            parsed = parsed.astimezone(timezone.utc)
        return parsed.hour
    except (ValueError, TypeError):
        return None


def decode_transaction(raw_scenario: Dict[str, Any], context: Dict[str, Any], onchain_payload: Dict[str, Any]) -> Dict[str, Any]:
    pattern = raw_scenario.get("pattern", "routine")

    tx = onchain_payload.get("transaction") if onchain_payload else None
    block = onchain_payload.get("block") if onchain_payload else None

    onchain_hash = context.get("onchain_hash")
    tx_id = (tx or {}).get("hash") or onchain_hash or context.get("scenario_hash")

    # --- Deterministic calldata decode -------------------------------------
    decoded_call = decode_calldata(raw_scenario.get("input") or (tx or {}).get("input"))
    method = decoded_call.get("method") or FUNCTION_BY_PATTERN.get(pattern, "unknown")
    method_id = decoded_call.get("method_id") or raw_scenario.get("method_id")
    params = decoded_call.get("params", {})

    # --- Amount: prefer decoded calldata, then on-chain value, then seed ----
    amount = None
    raw_amount = decoded_call.get("raw_amount")
    if raw_amount is not None:
        amount = raw_amount / (10 ** TOKEN_DECIMALS)
    if amount is None and tx and tx.get("value"):
        amount = _amount_from_wei(tx.get("value"))
    if amount is None:
        amount = _amount_from_wei(raw_scenario.get("value"))
    if amount is None:
        amount = raw_scenario.get("amount")

    # --- Timestamp: prefer scenario block data, then on-chain block ---------
    dt = (
        raw_scenario.get("block_datetime")
        or _iso_from_hex_timestamp(raw_scenario.get("block_timestamp"))
        or _iso_from_hex_timestamp((block or {}).get("timestamp"))
    )

    # --- Hour: derive from the decoded timestamp, else fall back to seed -----
    hour = _hour_from_iso(dt)
    if hour is None:
        hour = raw_scenario.get("hour")

    wallet = raw_scenario.get("from") or (tx or {}).get("from")
    to_address = raw_scenario.get("to") or (tx or {}).get("to")
    counterparty = raw_scenario.get("counterparty") or params.get("to")

    decoded = {
        "hash": tx_id,
        "transaction_id": tx_id,
        "scenario_hash": context.get("scenario_hash"),
        "onchain_hash": context.get("onchain_hash"),
        "lookup_type": context.get("lookup_type"),
        # Method identity (backward-compatible "function" plus richer fields).
        "function": method,
        "method": method,
        "method_id": method_id,
        "method_signature": decoded_call.get("signature"),
        "decoded_params": params,
        "input": raw_scenario.get("input") or (tx or {}).get("input"),
        "hour": hour,
        "amount": amount,
        "value": raw_scenario.get("value") or (tx or {}).get("value"),
        "datetime": dt,
        "client_id": raw_scenario.get("client_id"),
        # On-chain identity / provenance.
        "wallet": wallet,
        "from": wallet,
        "to": to_address,
        "counterparty": counterparty,
        "token": raw_scenario.get("token"),
        "network": raw_scenario.get("network"),
        "block_number": raw_scenario.get("block_number") or (block or {}).get("number"),
        "block_timestamp": raw_scenario.get("block_timestamp") or (block or {}).get("timestamp"),
        "settlement_reference": raw_scenario.get("settlement_reference"),
        # Rule-facing signals (preserved for the deterministic rule engine).
        "pattern": pattern,
        "oracle_status": raw_scenario.get("oracle_status"),
        "mint_status": raw_scenario.get("mint_status"),
        "duplicate_po": raw_scenario.get("duplicate_po", False),
        "summary": raw_scenario.get("summary", ""),
    }

    if onchain_payload:
        decoded["onchain"] = {
            "transaction": tx,
            "receipt": onchain_payload.get("receipt"),
            "block": block,
        }

    return decoded
