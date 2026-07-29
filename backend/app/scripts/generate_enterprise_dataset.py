"""Deterministic UK corporate-banking demo dataset generator.

One command:  python -m app.scripts.generate_enterprise_dataset [--seed 42] [--anchor 2026-07-25]

What it builds (all deterministic given the same seed + anchor date):

  1. sample_data/client_registry.json
        UK registered companies, LLPs, trusts + corporate-affiliated HNWIs
        (CEOs/CFOs/directors/trustees). Every customer keeps the exact field
        shape the pipeline already consumes (wallet_address, balance,
        daily_limit, expected_window_*, expected_behaviour, ...), so the
        decoder/enricher/rule-engine/narrator need no changes.

  2. sample_data/scenarios/transactions.json
        The CURATED, on-Hyperledger-Fabric, investigatable transactions
        (~2-3 per company). These are the ones seed_fabric commits to the
        ledger and that a judge can look up in the dashboard. Amounts/flags are
        engineered so that, between them, all eight anomaly rules (R-01..R-08)
        fire across normal / suspicious / high-risk / critical combinations.

  3. sample_data/generated/warehouse_history.jsonl
        Hundreds of OFF-CHAIN background transactions (~2-3 months) that live in
        the enterprise warehouse only. They give every customer a realistic
        history so behaviour/customer risk and the contextual rules (cycling,
        reconciliation break, duplicate PO) have prior context.

  4. sample_data/generated/enterprise_manifest.json
        Human-readable "what's in the demo" file: companies, account
        hierarchy, blockchain wallets, escrow arrangements, purchase-orders /
        invoices, corporate relationships, and the explicit list of the
        transactions that are committed to Hyperledger Fabric (with their hash
        keys) for the live on-chain / off-chain verification demo.

The two original seed customers (c001 ABC Ltd, c002 Delta Partners) and the
five original 0xseed00N scenarios are PRESERVED verbatim so the existing test
suite keeps passing. Re-running the generator is idempotent: previously
generated rows (tagged ``"generated": true``) are replaced, anchors are kept.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[3]
CLIENT_FILE = ROOT / "sample_data" / "client_registry.json"
SCENARIO_FILE = ROOT / "sample_data" / "scenarios" / "transactions.json"
GENERATED_DIR = ROOT / "sample_data" / "generated"
HISTORY_FILE = GENERATED_DIR / "warehouse_history.jsonl"
MANIFEST_FILE = GENERATED_DIR / "enterprise_manifest.json"

# The GBPT / Digital Passbook token contract every settlement is booked against
# (kept identical to the original seeds so nothing downstream shifts).
TOKEN_CONTRACT = "0xda1a0f5e7b9c3d1f2a4b6c8d0e2f4a6b8c0d2e40"
TOKEN = "GBPT"
NETWORK = "Hyperledger Fabric"
FABRIC_CHANNEL = "corporate-banking"
FABRIC_CHAINCODE = "transaction-intelligence"

# EVM-style function selectors already understood by the deterministic decoder.
SELECTOR_DEPOSIT = "0xb6b55f25"
SELECTOR_WITHDRAW = "0x2e1a7d4d"
SELECTOR_TRANSFER = "0xa9059cbb"

PRESERVED_CLIENT_IDS = {"c001", "c002"}
PRESERVED_SCENARIO_HASHES = {"0xseed001", "0xseed002", "0xseed003", "0xseed004", "0xseed005"}


# ---------------------------------------------------------------------------
# Deterministic primitives
# ---------------------------------------------------------------------------
def _h256(*parts: Any) -> str:
    """Stable 0x + 64-hex transaction hash key derived from logical fields.

    Uses SHA3-256 over a canonical string so hashes are reproducible for a given
    seed and independent of the anchor date (they never drift between runs).
    """
    payload = "|".join(str(p) for p in parts)
    return "0x" + hashlib.sha3_256(payload.encode("utf-8")).hexdigest()


def _wallet(*parts: Any) -> str:
    payload = "|".join(str(p) for p in parts)
    return "0x" + hashlib.sha3_256(("wallet|" + payload).encode("utf-8")).hexdigest()[:40]


def _to_wei_hex(amount: float) -> str:
    return hex(int(round(amount * (10 ** 18))))


def _encode_uint256(value: int) -> str:
    return f"{value:064x}"


def _encode_address(addr: str) -> str:
    return f"{int(addr, 16):064x}"


def _build_input(method: str, amount: float, counterparty: Optional[str] = None) -> Tuple[str, str]:
    """Return (method_id, calldata) consistent with the on-chain decoder."""
    wei = int(round(amount * (10 ** 18)))
    if method == "deposit":
        return SELECTOR_DEPOSIT, SELECTOR_DEPOSIT + _encode_uint256(wei)
    if method == "withdraw":
        return SELECTOR_WITHDRAW, SELECTOR_WITHDRAW + _encode_uint256(wei)
    # transfer(address,uint256)
    target = counterparty or TOKEN_CONTRACT
    return SELECTOR_TRANSFER, SELECTOR_TRANSFER + _encode_address(target) + _encode_uint256(wei)


def _hex_ts(dt: datetime) -> str:
    return hex(int(dt.timestamp()))


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


# ---------------------------------------------------------------------------
# Static, curated UK corporate directory (quality over random noise)
# ---------------------------------------------------------------------------
# Each company drives: risk tier, operating window, balance / daily limit (so
# R-02 / R-06 thresholds are predictable), sector, relationship manager and the
# UK account structure it operates.
COMPANIES: List[Dict[str, Any]] = [
    {
        "id": "c003", "name": "Thornbridge Holdings PLC", "entity_type": "PLC",
        "companies_house": "04477201", "sic": "64209 (Holding companies)",
        "sector": "Corporate Group / Holding", "segment": "Corporate", "risk_tier": "Medium",
        "kyc": "Verified", "rm": "Priya Nair", "window": (8, 18),
        "balance": 8_500_000, "daily_limit": 4_000_000,
        "accounts": ["Corporate Current Account", "Treasury Account", "Reserve Account"],
    },
    {
        "id": "c004", "name": "Thornbridge Manufacturing Ltd", "entity_type": "LTD",
        "companies_house": "05512884", "sic": "28490 (Machine tools)",
        "sector": "Manufacturing", "segment": "Commercial", "risk_tier": "Low",
        "kyc": "Verified", "rm": "Tom Fraser", "window": (7, 17),
        "balance": 2_200_000, "daily_limit": 900_000,
        "accounts": ["Business Current Account", "Payroll Account", "Foreign Currency Account"],
    },
    {
        "id": "c005", "name": "Meridian Property Developments Ltd", "entity_type": "LTD",
        "companies_house": "07781233", "sic": "41100 (Development of building projects)",
        "sector": "Property Development", "segment": "Commercial", "risk_tier": "High",
        "kyc": "Enhanced", "rm": "Sofia Rossi", "window": (9, 17),
        "balance": 5_000_000, "daily_limit": 3_500_000,
        "accounts": ["Business Current Account", "Escrow Account", "Loan Account"],
    },
    {
        "id": "c006", "name": "Caledonia Legal LLP", "entity_type": "LLP",
        "companies_house": "OC401882", "sic": "69102 (Solicitors)",
        "sector": "Legal Services", "segment": "Commercial", "risk_tier": "Medium",
        "kyc": "Verified", "rm": "Priya Nair", "window": (9, 18),
        "balance": 3_400_000, "daily_limit": 1_500_000,
        "accounts": ["Business Current Account", "Client Money Account", "Escrow Account"],
    },
    {
        "id": "c007", "name": "Sterling Asset Management Ltd", "entity_type": "LTD",
        "companies_house": "06612907", "sic": "66300 (Fund management)",
        "sector": "Investment / Fund Management", "segment": "Institutional", "risk_tier": "High",
        "kyc": "Enhanced", "rm": "Marcus Bell", "window": (7, 19),
        "balance": 12_000_000, "daily_limit": 6_000_000,
        "accounts": ["Corporate Current Account", "Investment Account", "Settlement Account", "Foreign Currency Account"],
    },
    {
        "id": "c008", "name": "Brightwave Technologies Ltd", "entity_type": "LTD",
        "companies_house": "09912045", "sic": "62012 (Business software development)",
        "sector": "Technology", "segment": "Commercial", "risk_tier": "Medium",
        "kyc": "Verified", "rm": "Tom Fraser", "window": (9, 18),
        "balance": 1_600_000, "daily_limit": 700_000,
        "accounts": ["Business Current Account", "Payroll Account", "Merchant Settlement Account"],
    },
    {
        "id": "c009", "name": "Harbour Logistics Group Ltd", "entity_type": "LTD",
        "companies_house": "03349871", "sic": "49410 (Freight transport by road)",
        "sector": "Logistics", "segment": "Commercial", "risk_tier": "Medium",
        "kyc": "Verified", "rm": "Sofia Rossi", "window": (6, 20),
        "balance": 2_800_000, "daily_limit": 1_200_000,
        "accounts": ["Business Current Account", "Collections Account", "Foreign Currency Account"],
    },
    {
        "id": "c010", "name": "Northgate Healthcare Trust", "entity_type": "Trust",
        "companies_house": "RC000914", "sic": "86101 (Hospital activities)",
        "sector": "Healthcare / Public Sector", "segment": "Public Sector", "risk_tier": "Low",
        "kyc": "Verified", "rm": "Marcus Bell", "window": (8, 18),
        "balance": 6_500_000, "daily_limit": 2_000_000,
        "accounts": ["Corporate Current Account", "Trust Account", "Payroll Account"],
    },
    {
        "id": "c011", "name": "Albion Insurance PLC", "entity_type": "PLC",
        "companies_house": "02201455", "sic": "65120 (Non-life insurance)",
        "sector": "Insurance", "segment": "Institutional", "risk_tier": "Medium",
        "kyc": "Enhanced", "rm": "Priya Nair", "window": (8, 18),
        "balance": 15_000_000, "daily_limit": 5_000_000,
        "accounts": ["Corporate Current Account", "Treasury Account", "Client Money Account", "Reserve Account"],
    },
    {
        "id": "c012", "name": "Kingsway Retail Ltd", "entity_type": "LTD",
        "companies_house": "04998120", "sic": "47190 (Retail sale in non-specialised stores)",
        "sector": "Retail Chain", "segment": "Commercial", "risk_tier": "Medium",
        "kyc": "Verified", "rm": "Tom Fraser", "window": (7, 21),
        "balance": 3_100_000, "daily_limit": 1_400_000,
        "accounts": ["Business Current Account", "Merchant Settlement Account", "Collections Account"],
    },
]

# Corporate-affiliated High Net Worth Individuals (minimal retail presence).
HNWIS: List[Dict[str, Any]] = [
    {
        "id": "h001", "name": "Jonathan Ashcroft", "role": "Group CEO",
        "segment": "Private / Executive", "risk_tier": "Medium", "kyc": "Enhanced",
        "rm": "Priya Nair", "window": (7, 20), "balance": 4_200_000, "daily_limit": 1_000_000,
        "affiliations": [("c003", "Chief Executive & Director"), ("c004", "Director")],
        "accounts": ["Private Current Account", "Investment Account"],
    },
    {
        "id": "h002", "name": "Priya Raman", "role": "Chief Financial Officer",
        "segment": "Private / Executive", "risk_tier": "Medium", "kyc": "Enhanced",
        "rm": "Marcus Bell", "window": (8, 19), "balance": 2_600_000, "daily_limit": 750_000,
        "affiliations": [("c007", "CFO & Authorised Signatory")],
        "accounts": ["Private Current Account", "Investment Account"],
    },
    {
        "id": "h003", "name": "David Whitmore", "role": "Beneficial Owner",
        "segment": "Private / UHNW", "risk_tier": "High", "kyc": "Enhanced",
        "rm": "Sofia Rossi", "window": (9, 17), "balance": 9_800_000, "daily_limit": 2_500_000,
        "affiliations": [("c005", "Beneficial Owner (75%) & Director")],
        "accounts": ["Private Current Account", "Investment Account", "Reserve Account"],
    },
    {
        "id": "h004", "name": "Eleanor Voss", "role": "Trustee",
        "segment": "Private / Trustee", "risk_tier": "Low", "kyc": "Verified",
        "rm": "Marcus Bell", "window": (9, 17), "balance": 1_400_000, "daily_limit": 500_000,
        "affiliations": [("c010", "Chair of Trustees")],
        "accounts": ["Trust Account", "Private Current Account"],
    },
    {
        "id": "h005", "name": "Alexander Kingsley", "role": "Family Office Principal",
        "segment": "Private / Family Office", "risk_tier": "High", "kyc": "Enhanced",
        "rm": "Marcus Bell", "window": (8, 18), "balance": 22_000_000, "daily_limit": 5_000_000,
        "affiliations": [("c007", "Family Office Client & Investor")],
        "accounts": ["Private Current Account", "Investment Account", "Foreign Currency Account"],
    },
]

# Corporate relationship graph (drives cross-entity investigations + manifest).
RELATIONSHIPS: List[Dict[str, str]] = [
    {"type": "parent_of", "from": "c003", "to": "c004", "detail": "Wholly owned subsidiary"},
    {"type": "joint_venture", "from": "c003", "to": "c005", "detail": "50/50 development JV: Thornbridge / Meridian"},
    {"type": "group_treasury", "from": "c003", "to": "c003", "detail": "Group treasury operated centrally"},
    {"type": "beneficial_owner", "from": "h003", "to": "c005", "detail": "75% beneficial ownership"},
    {"type": "director", "from": "h001", "to": "c003", "detail": "Group CEO & Director"},
    {"type": "director", "from": "h001", "to": "c004", "detail": "Non-executive Director"},
    {"type": "authorised_signatory", "from": "h002", "to": "c007", "detail": "Primary authorised signatory"},
    {"type": "trustee", "from": "h004", "to": "c010", "detail": "Chair of Trustees"},
    {"type": "investor", "from": "h005", "to": "c007", "detail": "Family office segregated mandate"},
    {"type": "banking_counterparty", "from": "c006", "to": "c005", "detail": "Conveyancing solicitor for JV land purchase"},
]

# UK payment rails + corporate transaction types for realistic references.
PAYMENT_RAILS = [
    "Faster Payments", "CHAPS", "Bacs Credit", "Bacs Direct Debit",
    "Internal Book Transfer", "Standing Order", "SWIFT International", "SEPA Credit Transfer",
]

TRANSACTION_TYPES = [
    "Supplier Payment", "Invoice Settlement", "Payroll", "VAT Payment", "Corporation Tax",
    "Commercial Rent", "Treasury Transfer", "Intercompany Transfer", "FX Settlement",
    "Dividend Distribution", "Loan Repayment", "Merchant Settlement", "Insurance Premium",
    "Pension Contribution", "Collections Receipt",
]

RM_PROFILES = {
    "Supplier Payment": "supplier settlements to trade creditors",
    "Payroll": "monthly payroll processing for staff",
    "Treasury Transfer": "intra-group treasury sweeps",
    "Invoice Settlement": "settlement of approved supplier invoices",
    "VAT Payment": "quarterly VAT remittance to HMRC",
}


# ---------------------------------------------------------------------------
# Registry construction
# ---------------------------------------------------------------------------
def _behaviour(window: Tuple[int, int], amount_lo: int, amount_hi: int, counterparties: List[str], desc: str) -> Dict[str, Any]:
    return {
        "window_hours": [window[0], window[1]],
        "typical_amount_range": [amount_lo, amount_hi],
        "typical_tx_per_day": [1, 5],
        "known_counterparties": counterparties,
        "description": desc,
    }


def _account_records(owner_id: str, owner_name: str, account_types: List[str]) -> List[Dict[str, Any]]:
    accounts: List[Dict[str, Any]] = []
    for idx, acc_type in enumerate(account_types):
        sort_code = f"{20 + idx:02d}-{(int(owner_id[-2:] or '0') * 7 + idx) % 99:02d}-{(idx * 13 + 11) % 99:02d}"
        acc_no = f"{(abs(hash(owner_id + acc_type)) % 90000000) + 10000000:08d}"
        currency = "GBP"
        if "Foreign Currency" in acc_type:
            currency = "USD"
        accounts.append(
            {
                "account_id": f"{owner_id}-A{idx + 1}",
                "account_type": acc_type,
                "sort_code": sort_code,
                "account_number": acc_no,
                "iban": f"GB{(idx * 29 + 47) % 89 + 10:02d}LOYD{sort_code.replace('-', '')}{acc_no}",
                "currency": currency,
                "wallet_address": _wallet(owner_id, acc_type),
                "on_ledger": True,
            }
        )
    return accounts


def build_customers(rng: random.Random) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Return (client_registry_entries, account_manifest_entries) for generated customers."""
    registry: List[Dict[str, Any]] = []
    account_manifest: List[Dict[str, Any]] = []

    for company in COMPANIES:
        window = company["window"]
        wallet = _wallet(company["id"], "primary")
        accounts = _account_records(company["id"], company["name"], company["accounts"])
        lo = int(company["daily_limit"] * 0.05)
        hi = int(company["daily_limit"] * 0.4)
        primary_cp = _wallet(company["id"], "supplier-1")
        registry.append(
            {
                "client_id": company["id"],
                "name": company["name"],
                "wallet_address": wallet,
                "balance": company["balance"],
                "daily_limit": company["daily_limit"],
                "token": TOKEN,
                "kyc_status": company["kyc"],
                "risk_tier": company["risk_tier"],
                "segment": company["segment"],
                "relationship_manager": company["rm"],
                "expected_window_start": window[0],
                "expected_window_end": window[1],
                "entity_type": company["entity_type"],
                "companies_house_number": company["companies_house"],
                "sic_code": company["sic"],
                "sector": company["sector"],
                "primary_account_id": accounts[0]["account_id"],
                "expected_behaviour": _behaviour(
                    window, lo, hi, [TOKEN_CONTRACT, primary_cp],
                    f"{company['sector']} corporate flows within {window[0]:02d}:00-{window[1]:02d}:00; "
                    f"regular supplier settlements and treasury activity.",
                ),
                "generated": True,
            }
        )
        account_manifest.append(
            {
                "owner_id": company["id"],
                "owner_name": company["name"],
                "owner_kind": "company",
                "primary_wallet": wallet,
                "accounts": accounts,
            }
        )

    for person in HNWIS:
        window = person["window"]
        wallet = _wallet(person["id"], "primary")
        accounts = _account_records(person["id"], person["name"], person["accounts"])
        lo = int(person["daily_limit"] * 0.05)
        hi = int(person["daily_limit"] * 0.5)
        registry.append(
            {
                "client_id": person["id"],
                "name": person["name"],
                "wallet_address": wallet,
                "balance": person["balance"],
                "daily_limit": person["daily_limit"],
                "token": TOKEN,
                "kyc_status": person["kyc"],
                "risk_tier": person["risk_tier"],
                "segment": person["segment"],
                "relationship_manager": person["rm"],
                "expected_window_start": window[0],
                "expected_window_end": window[1],
                "entity_type": "Individual (HNWI)",
                "role": person["role"],
                "affiliations": [
                    {"company_id": cid, "role": role} for cid, role in person["affiliations"]
                ],
                "primary_account_id": accounts[0]["account_id"],
                "expected_behaviour": _behaviour(
                    window, lo, hi, [TOKEN_CONTRACT],
                    f"{person['role']} personal wealth flows; investment settlements and distributions.",
                ),
                "generated": True,
            }
        )
        account_manifest.append(
            {
                "owner_id": person["id"],
                "owner_name": person["name"],
                "owner_kind": "hnwi",
                "role": person["role"],
                "primary_wallet": wallet,
                "accounts": accounts,
            }
        )

    return registry, account_manifest


# ---------------------------------------------------------------------------
# Curated on-Fabric scenario construction (rule-triggering)
# ---------------------------------------------------------------------------
# For each company we emit 2-3 curated transactions. A scenario "spec" declares
# the rule combination it is engineered to exercise; amounts are expressed
# relative to the customer's balance/daily_limit so thresholds fire predictably.
#
# rule map (for reference):
#   R-01 off-hours  : hour outside window
#   R-02 full-bal   : amount >= 0.98 * balance
#   R-03 cycling    : pattern=cycling (+>=3 in window, supplied by history)
#   R-04 recon_break: pattern=recon_break (+prior in window, supplied by history)
#   R-05 oracle     : oracle_status=unknown
#   R-06 near-limit : amount > 0.95 * daily_limit
#   R-07 dup PO     : duplicate_po=true (+prior in window, supplied by history)
#   R-08 mint fail  : mint_status=failed

def _customer_index(registry: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """Index normalized registry entries by client_id (has expected_window_* etc.)."""
    return {entry["client_id"]: entry for entry in registry}


# (client_id, tier, method, txn_type, rail, ref_kind, rule_flags)
# rule_flags controls which anomaly conditions are engineered in.
SCENARIO_SPECS: List[Dict[str, Any]] = [
    # --- Thornbridge Holdings (group treasury) ---
    {"client": "c003", "tier": "normal", "method": "deposit", "type": "Treasury Transfer",
     "rail": "CHAPS", "ref": "contract", "flags": []},
    {"client": "c003", "tier": "high", "method": "transfer", "type": "Intercompany Transfer",
     "rail": "Internal Book Transfer", "ref": "contract", "flags": ["near_limit", "off_hours"]},
    # --- Thornbridge Manufacturing (payroll + supplier) ---
    {"client": "c004", "tier": "normal", "method": "deposit", "type": "Payroll",
     "rail": "Bacs Credit", "ref": "payroll", "flags": []},
    {"client": "c004", "tier": "suspicious", "method": "transfer", "type": "Supplier Payment",
     "rail": "Faster Payments", "ref": "invoice", "flags": ["dup_po"]},
    # --- Meridian Property (escrow, high risk developer) ---
    {"client": "c005", "tier": "critical", "method": "withdraw", "type": "Escrow Release",
     "rail": "CHAPS", "ref": "escrow", "flags": ["full_balance", "off_hours"]},
    {"client": "c005", "tier": "high", "method": "transfer", "type": "Supplier Payment",
     "rail": "Faster Payments", "ref": "invoice", "flags": ["oracle_unknown", "near_limit"]},
    # --- Caledonia Legal (client money) ---
    {"client": "c006", "tier": "normal", "method": "deposit", "type": "Invoice Settlement",
     "rail": "Faster Payments", "ref": "invoice", "flags": []},
    {"client": "c006", "tier": "critical", "method": "withdraw", "type": "Escrow Release",
     "rail": "CHAPS", "ref": "escrow", "flags": ["recon_break", "oracle_unknown", "mint_fail"]},
    # --- Sterling Asset Management (investment firm) ---
    {"client": "c007", "tier": "high", "method": "transfer", "type": "FX Settlement",
     "rail": "SWIFT International", "ref": "contract", "flags": ["cycling"]},
    {"client": "c007", "tier": "suspicious", "method": "withdraw", "type": "Dividend Distribution",
     "rail": "CHAPS", "ref": "contract", "flags": ["near_limit"]},
    # --- Brightwave Technologies ---
    {"client": "c008", "tier": "normal", "method": "deposit", "type": "Merchant Settlement",
     "rail": "Bacs Credit", "ref": "invoice", "flags": []},
    {"client": "c008", "tier": "high", "method": "withdraw", "type": "Supplier Payment",
     "rail": "Faster Payments", "ref": "invoice", "flags": ["mint_fail", "off_hours"]},
    # --- Harbour Logistics ---
    {"client": "c009", "tier": "suspicious", "method": "transfer", "type": "Supplier Payment",
     "rail": "SWIFT International", "ref": "invoice", "flags": ["oracle_unknown"]},
    {"client": "c009", "tier": "high", "method": "transfer", "type": "Intercompany Transfer",
     "rail": "Internal Book Transfer", "ref": "contract", "flags": ["cycling", "off_hours"]},
    # --- Northgate Healthcare Trust ---
    {"client": "c010", "tier": "normal", "method": "deposit", "type": "Pension Contribution",
     "rail": "Bacs Credit", "ref": "payroll", "flags": []},
    {"client": "c010", "tier": "suspicious", "method": "withdraw", "type": "Supplier Payment",
     "rail": "CHAPS", "ref": "invoice", "flags": ["near_limit"]},
    # --- Albion Insurance ---
    {"client": "c011", "tier": "normal", "method": "deposit", "type": "Insurance Premium",
     "rail": "Bacs Direct Debit", "ref": "contract", "flags": []},
    {"client": "c011", "tier": "critical", "method": "withdraw", "type": "Treasury Transfer",
     "rail": "CHAPS", "ref": "contract", "flags": ["full_balance"]},
    # --- Kingsway Retail ---
    {"client": "c012", "tier": "normal", "method": "deposit", "type": "Merchant Settlement",
     "rail": "Bacs Credit", "ref": "invoice", "flags": []},
    {"client": "c012", "tier": "suspicious", "method": "transfer", "type": "Supplier Payment",
     "rail": "Faster Payments", "ref": "invoice", "flags": ["dup_po", "off_hours"]},
    # --- HNWI: director self-payment style ---
    {"client": "h001", "tier": "high", "method": "withdraw", "type": "Dividend Distribution",
     "rail": "CHAPS", "ref": "contract", "flags": ["near_limit", "off_hours"]},
    {"client": "h003", "tier": "critical", "method": "withdraw", "type": "Loan Repayment",
     "rail": "CHAPS", "ref": "escrow", "flags": ["full_balance"]},
    {"client": "h005", "tier": "high", "method": "transfer", "type": "FX Settlement",
     "rail": "SWIFT International", "ref": "contract", "flags": ["cycling"]},
]


def _amount_for_flags(customer: Dict[str, Any], flags: List[str], rng: random.Random) -> float:
    balance = float(customer["balance"])
    daily_limit = float(customer["daily_limit"])
    if "full_balance" in flags:
        return round(balance * rng.uniform(0.985, 0.999), 2)
    if "near_limit" in flags:
        return round(daily_limit * rng.uniform(0.955, 0.99), 2)
    # A routine amount inside typical behaviour, safely below the limit.
    return round(daily_limit * rng.uniform(0.08, 0.35), 2)


def _hour_for_flags(customer: Dict[str, Any], flags: List[str], rng: random.Random) -> int:
    start, end = int(customer["expected_window_start"]), int(customer["expected_window_end"])
    if "off_hours" in flags:
        # Pick an hour clearly outside the window (late night / early morning).
        return rng.choice([h for h in (2, 3, 4, 5, 22, 23) if h < start or h > end] or [23])
    return rng.randint(start + 1, max(start + 1, end - 1))


def _reference(ref_kind: str, client_id: str, seq: int) -> Dict[str, str]:
    year = 2026
    mapping = {
        "invoice": ("Invoice", f"INV-{client_id.upper()}-{year}-{1000 + seq:04d}"),
        "payroll": ("Payroll Batch", f"PAY-{client_id.upper()}-{year}-{seq:03d}"),
        "escrow": ("Escrow", f"ESC-{year}-{2000 + seq:04d}"),
        "contract": ("Contract", f"CTR-{client_id.upper()}-{year}-{seq:03d}"),
    }
    label, value = mapping.get(ref_kind, ("Reference", f"REF-{seq:05d}"))
    return {"reference_type": label, "reference_id": value}


def build_scenarios(
    rng: random.Random, anchor: datetime, base_block: int, registry: List[Dict[str, Any]]
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Return (scenario_records, fabric_demo_manifest)."""
    customers = _customer_index(registry)
    scenarios: List[Dict[str, Any]] = []
    fabric_demo: List[Dict[str, Any]] = []

    per_client_seq: Dict[str, int] = {}
    for i, spec in enumerate(SCENARIO_SPECS):
        client_id = spec["client"]
        customer = customers[client_id]
        seq = per_client_seq.get(client_id, 0) + 1
        per_client_seq[client_id] = seq
        flags = spec["flags"]

        amount = _amount_for_flags(customer, flags, rng)
        hour = _hour_for_flags(customer, flags, rng)
        # Spread curated txns across the last ~3 weeks; 2-3 per company land on
        # the same or nearby days (as requested for the on-ledger demo).
        day_offset = rng.randint(1, 21)
        dt = (anchor - timedelta(days=day_offset)).replace(
            hour=hour, minute=rng.randint(0, 59), second=0, microsecond=0, tzinfo=timezone.utc
        )

        pattern = "routine"
        if "cycling" in flags:
            pattern = "cycling"
        elif "recon_break" in flags:
            pattern = "recon_break"

        oracle_status = "unknown" if "oracle_unknown" in flags else "approved"
        mint_status = "failed" if "mint_fail" in flags else "ok"
        duplicate_po = "dup_po" in flags

        wallet = customer.get("wallet_address") or _wallet(client_id, "primary")
        counterparty = _wallet(client_id, f"beneficiary-{seq}")
        method_id, calldata = _build_input(spec["method"], amount, counterparty)
        ref = _reference(spec["ref"], client_id, seq)

        tx_hash = _h256("scenario", client_id, seq, spec["method"], spec["type"])
        settlement_ref = f"SET-{dt.strftime('%Y-%m%d')}-{client_id.upper()}{seq:02d}"

        summary = _scenario_summary(customer, spec, flags, amount)

        record: Dict[str, Any] = {
            "hash": tx_hash,
            "client_id": client_id,
            "hour": hour,
            "amount": amount,
            "pattern": pattern,
            "oracle_status": oracle_status,
            "mint_status": mint_status,
            "duplicate_po": duplicate_po,
            "summary": summary,
            "from": wallet,
            "to": TOKEN_CONTRACT,
            "counterparty": counterparty,
            "method": f"{spec['method']}(uint256)" if spec["method"] != "transfer" else "transfer(address,uint256)",
            "method_id": method_id,
            "input": calldata,
            "value": _to_wei_hex(amount),
            "block_number": base_block + i * 7 + 1,
            "block_timestamp": _hex_ts(dt),
            "block_datetime": _iso(dt),
            "network": NETWORK,
            "token": TOKEN,
            "settlement_reference": settlement_ref,
            # Enterprise / commercial-document context (ignored by decoder, used
            # by the dashboard + manifest for realistic narration).
            "transaction_type": spec["type"],
            "payment_rail": spec["rail"],
            "reference_type": ref["reference_type"],
            "reference_id": ref["reference_id"],
            "risk_tier_intent": spec["tier"],
            "account_id": customer.get("primary_account_id", f"{client_id}-A1"),
            # Blockchain verification metadata (filled/confirmed by seed_fabric on
            # a live network; deterministic values used for the offline demo).
            "fabric": {
                "channel": FABRIC_CHANNEL,
                "chaincode": FABRIC_CHAINCODE,
                "tx_id": tx_hash,
                "block_number": base_block + i * 7 + 1,
                "endorsement_status": "VALID",
                "validation_code": "VALID",
                "smart_contract": "TransactionIntelligence",
                "ledger_timestamp": _iso(dt),
                "verification_result": "verified",
            },
            "generated": True,
            "on_fabric": True,
        }
        scenarios.append(record)
        fabric_demo.append(
            {
                "client_id": client_id,
                "client_name": customer["name"],
                "hash": tx_hash,
                "transaction_type": spec["type"],
                "amount": amount,
                "token": TOKEN,
                "payment_rail": spec["rail"],
                "reference_id": ref["reference_id"],
                "settlement_reference": settlement_ref,
                "block_datetime": _iso(dt),
                "engineered_rules": _expected_rules(spec, flags),
                "risk_tier_intent": spec["tier"],
            }
        )

    return scenarios, fabric_demo


def _expected_rules(spec: Dict[str, Any], flags: List[str]) -> List[str]:
    rules: List[str] = []
    if "off_hours" in flags:
        rules.append("R-01")
    if "full_balance" in flags:
        rules.append("R-02")
    if "cycling" in flags:
        rules.append("R-03")
    if "recon_break" in flags:
        rules.append("R-04")
    if "oracle_unknown" in flags:
        rules.append("R-05")
    if "near_limit" in flags:
        rules.append("R-06")
    if "dup_po" in flags:
        rules.append("R-07")
    if "mint_fail" in flags:
        rules.append("R-08")
    return rules


def _scenario_summary(customer: Dict[str, Any], spec: Dict[str, Any], flags: List[str], amount: float) -> str:
    name = customer["name"]
    txn = spec["type"].lower()
    if not flags:
        return f"Routine {txn} by {name} within expected profile."
    notes = []
    if "off_hours" in flags:
        notes.append("outside operating window")
    if "full_balance" in flags:
        notes.append("near full-balance movement")
    if "near_limit" in flags:
        notes.append("close to daily limit")
    if "oracle_unknown" in flags:
        notes.append("unrecognised settlement oracle")
    if "mint_fail" in flags:
        notes.append("failed mint/settlement leg")
    if "cycling" in flags:
        notes.append("part of a cycling sequence")
    if "recon_break" in flags:
        notes.append("reconciliation break")
    if "dup_po" in flags:
        notes.append("duplicate purchase-order reference")
    return f"{spec['type']} by {name} flagged for: " + ", ".join(notes) + "."


# ---------------------------------------------------------------------------
# Off-chain warehouse history construction (hundreds of background txns)
# ---------------------------------------------------------------------------
def build_history(
    rng: random.Random, anchor: datetime, registry: List[Dict[str, Any]], history_days: int = 75
) -> List[Dict[str, Any]]:
    """Generate ~2-3 months of routine background transactions per customer.

    A handful of prior pattern events (cycling / recon_break / duplicate PO) are
    sprinkled in so the contextual rules have genuine in-window history when a
    curated on-Fabric transaction of the same kind is investigated.
    """
    customers = _customer_index(registry)
    rows: List[Dict[str, Any]] = []
    seq = 0

    for client_id, customer in customers.items():
        start, end = int(customer["expected_window_start"]), int(customer["expected_window_end"])
        daily_limit = float(customer["daily_limit"])
        # Volume scales gently with segment; companies busier than individuals.
        base_count = 22 if client_id.startswith("c") else 12
        count = base_count + rng.randint(0, 10)

        # Decide how many prior pattern events this customer carries.
        n_cycling = rng.randint(3, 5)
        n_recon = rng.randint(1, 2)
        n_dup_po = rng.randint(1, 2)

        for n in range(count):
            seq += 1
            day_offset = rng.randint(2, history_days)
            hour = rng.randint(start, end)
            off_hours = rng.random() < 0.08
            if off_hours:
                hour = rng.choice([6, 7, 19, 20, 21])
            dt = (anchor - timedelta(days=day_offset)).replace(
                hour=hour, minute=rng.randint(0, 59), second=0, microsecond=0, tzinfo=timezone.utc
            )
            amount = round(daily_limit * rng.uniform(0.04, 0.38), 2)

            pattern = "routine"
            duplicate_po = False
            if n_cycling > 0:
                pattern = "cycling"
                n_cycling -= 1
            elif n_recon > 0:
                pattern = "recon_break"
                n_recon -= 1
            elif n_dup_po > 0:
                duplicate_po = True
                n_dup_po -= 1

            txn_type = rng.choice(TRANSACTION_TYPES)
            rail = rng.choice(PAYMENT_RAILS)
            risk_score = 0
            if pattern in ("cycling", "recon_break") or duplicate_po or off_hours:
                risk_score = rng.choice([20, 30, 45])

            rows.append(
                {
                    "hash": _h256("history", client_id, seq),
                    "client_id": client_id,
                    "amount": amount,
                    "hour": hour,
                    "pattern": pattern,
                    "duplicate_po": duplicate_po,
                    "risk_score": risk_score,
                    "datetime": _iso(dt),
                    "transaction_type": txn_type,
                    "payment_rail": rail,
                    "token": TOKEN,
                    "source": "warehouse_history",
                    "generated": True,
                }
            )

    rows.sort(key=lambda r: r["datetime"])
    return rows


# ---------------------------------------------------------------------------
# Escrow / commercial-document manifest entities
# ---------------------------------------------------------------------------
def build_escrows(anchor: datetime) -> List[Dict[str, Any]]:
    return [
        {
            "escrow_id": "ESC-2026-2001",
            "purpose": "Property purchase (JV land acquisition)",
            "buyer": "c003 Thornbridge Holdings PLC",
            "seller": "External vendor: Rowan Estates Ltd",
            "beneficiary": "c005 Meridian Property Developments Ltd",
            "escrow_agent": "c006 Caledonia Legal LLP",
            "amount": 3_250_000,
            "token": TOKEN,
            "release_conditions": ["Signed SPA", "Land Registry search clear", "Both directors' approval"],
            "approval_status": "partially_approved",
            "release_schedule": [
                {"milestone": "Exchange", "percent": 10, "status": "released"},
                {"milestone": "Completion", "percent": 90, "status": "pending"},
            ],
            "dispute_status": "none",
            "blockchain_verification": {"channel": FABRIC_CHANNEL, "verification_result": "verified"},
        },
        {
            "escrow_id": "ESC-2026-2002",
            "purpose": "M&A consideration hold",
            "buyer": "c007 Sterling Asset Management Ltd",
            "seller": "c008 Brightwave Technologies Ltd (selling shareholders)",
            "beneficiary": "Selling shareholders",
            "escrow_agent": "c006 Caledonia Legal LLP",
            "amount": 4_800_000,
            "token": TOKEN,
            "release_conditions": ["Completion accounts agreed", "Warranty period elapsed"],
            "approval_status": "in_escrow",
            "release_schedule": [
                {"milestone": "Completion", "percent": 80, "status": "released"},
                {"milestone": "Warranty release (12m)", "percent": 20, "status": "pending"},
            ],
            "dispute_status": "under_review",
            "blockchain_verification": {"channel": FABRIC_CHANNEL, "verification_result": "verified"},
        },
        {
            "escrow_id": "ESC-2026-2003",
            "purpose": "Construction milestone release",
            "buyer": "c005 Meridian Property Developments Ltd",
            "seller": "Contractor: Blackwood Construction Ltd",
            "beneficiary": "Contractor",
            "escrow_agent": "c006 Caledonia Legal LLP",
            "amount": 1_950_000,
            "token": TOKEN,
            "release_conditions": ["Architect certificate", "Snagging complete"],
            "approval_status": "in_escrow",
            "release_schedule": [
                {"milestone": "Phase 1", "percent": 40, "status": "released"},
                {"milestone": "Phase 2", "percent": 60, "status": "pending"},
            ],
            "dispute_status": "none",
            "blockchain_verification": {"channel": FABRIC_CHANNEL, "verification_result": "verified"},
        },
    ]


def build_commercial_documents() -> Dict[str, List[Dict[str, Any]]]:
    return {
        "purchase_orders": [
            {"po_id": "PO-C004-2026-0450", "buyer": "c004", "supplier": "Sheffield Steel Supplies Ltd", "amount": 185_000, "status": "approved"},
            {"po_id": "PO-C009-2026-0912", "buyer": "c009", "supplier": "EuroFreight BV", "amount": 240_000, "status": "approved"},
            {"po_id": "PO-C012-2026-1180", "buyer": "c012", "supplier": "Northern Wholesale Ltd", "amount": 96_000, "status": "approved"},
        ],
        "invoices": [
            {"invoice_id": "INV-C004-2026-1002", "supplier": "Sheffield Steel Supplies Ltd", "po_id": "PO-C004-2026-0450", "amount": 185_000, "status": "duplicate_flagged"},
            {"invoice_id": "INV-C009-2026-1013", "supplier": "EuroFreight BV", "po_id": "PO-C009-2026-0912", "amount": 240_000, "status": "paid"},
            {"invoice_id": "INV-C012-2026-1180", "supplier": "Northern Wholesale Ltd", "po_id": "PO-C012-2026-1180", "amount": 96_000, "status": "duplicate_flagged"},
        ],
    }


# ---------------------------------------------------------------------------
# File IO helpers
# ---------------------------------------------------------------------------
def _load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _keep_anchors(entries: List[Dict[str, Any]], key: str, preserved: set) -> List[Dict[str, Any]]:
    """Keep only the original preserved anchors (drop previously generated rows)."""
    kept: List[Dict[str, Any]] = []
    for entry in entries:
        if entry.get("generated"):
            continue
        if entry.get(key) in preserved or not entry.get("generated", False):
            kept.append(entry)
    return kept


def generate(seed: int = 42, anchor: Optional[datetime] = None) -> Dict[str, Any]:
    rng = random.Random(seed)
    anchor = anchor or datetime.now(timezone.utc).replace(hour=12, minute=0, second=0, microsecond=0)

    # --- Customers -----------------------------------------------------
    existing_clients = _load_json(CLIENT_FILE, [])
    anchor_clients = [c for c in existing_clients if not c.get("generated") and c.get("client_id") in PRESERVED_CLIENT_IDS]
    # Fallback: if the original file was already replaced, keep any non-generated rows.
    if not anchor_clients:
        anchor_clients = [c for c in existing_clients if not c.get("generated")]
    new_clients, account_manifest = build_customers(rng)
    client_registry = anchor_clients + new_clients

    # --- Scenarios -----------------------------------------------------
    existing_scenarios = _load_json(SCENARIO_FILE, [])
    anchor_scenarios = [s for s in existing_scenarios if s.get("hash") in PRESERVED_SCENARIO_HASHES]
    base_block = 20_600_000
    # History/scenario builders read the normalized registry (expected_window_*,
    # balance, daily_limit, wallet_address) for the generated customers.
    new_scenarios, fabric_demo = build_scenarios(rng, anchor, base_block, new_clients)
    scenarios = anchor_scenarios + new_scenarios

    # --- Warehouse history --------------------------------------------
    history = build_history(rng, anchor, new_clients)

    # --- Escrows / commercial docs / manifest -------------------------
    escrows = build_escrows(anchor)
    commercial = build_commercial_documents()

    manifest = {
        "generated_at": _iso(datetime.now(timezone.utc)),
        "seed": seed,
        "anchor_date": anchor.date().isoformat(),
        "ledger": "hyperledger-fabric",
        "channel": FABRIC_CHANNEL,
        "chaincode": FABRIC_CHAINCODE,
        "token": TOKEN,
        "summary": {
            "companies": len(COMPANIES),
            "hnwis": len(HNWIS),
            "preserved_seed_customers": len(anchor_clients),
            "curated_on_fabric_transactions": len(new_scenarios),
            "warehouse_history_transactions": len(history),
            "escrows": len(escrows),
        },
        "corporate_directory": [
            {
                "client_id": c["id"], "name": c["name"], "entity_type": c["entity_type"],
                "companies_house_number": c["companies_house"], "sector": c["sector"],
                "risk_tier": c["risk_tier"], "relationship_manager": c["rm"],
            }
            for c in COMPANIES
        ],
        "hnwi_directory": [
            {"client_id": p["id"], "name": p["name"], "role": p["role"], "risk_tier": p["risk_tier"]}
            for p in HNWIS
        ],
        "account_hierarchy": account_manifest,
        "corporate_relationships": RELATIONSHIPS,
        "escrows": escrows,
        "commercial_documents": commercial,
        "fabric_demo_transactions": fabric_demo,
        "notes": [
            "fabric_demo_transactions are committed to Hyperledger Fabric by "
            "`python -m app.scripts.seed_fabric` and are individually verifiable "
            "on-chain and in the off-chain warehouse.",
            "engineered_rules lists the anomaly rules each curated transaction is "
            "designed to trigger (context-dependent rules R-03/R-04/R-07 also rely "
            "on the customer's warehouse history).",
        ],
    }

    # --- Write outputs -------------------------------------------------
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    with CLIENT_FILE.open("w", encoding="utf-8") as handle:
        json.dump(client_registry, handle, indent=2)
    with SCENARIO_FILE.open("w", encoding="utf-8") as handle:
        json.dump(scenarios, handle, indent=2)
    with HISTORY_FILE.open("w", encoding="utf-8") as handle:
        for row in history:
            handle.write(json.dumps(row) + "\n")
    with MANIFEST_FILE.open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2)

    return {
        "customers": len(client_registry),
        "scenarios": len(scenarios),
        "curated_on_fabric": len(new_scenarios),
        "history_rows": len(history),
        "escrows": len(escrows),
        "manifest": str(MANIFEST_FILE.relative_to(ROOT)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the UK corporate-banking demo dataset.")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic seed (default: 42)")
    parser.add_argument(
        "--anchor",
        type=str,
        default=None,
        help="Anchor date YYYY-MM-DD the history/scenarios are dated relative to "
        "(default: today, so history falls inside the demo lookback windows).",
    )
    args = parser.parse_args()

    anchor = None
    if args.anchor:
        anchor = datetime.fromisoformat(args.anchor).replace(
            hour=12, minute=0, second=0, microsecond=0, tzinfo=timezone.utc
        )

    result = generate(seed=args.seed, anchor=anchor)
    print("Enterprise dataset generated")
    print(f"  Customers (registry) : {result['customers']}")
    print(f"  Scenarios (total)    : {result['scenarios']}")
    print(f"  On-Fabric curated    : {result['curated_on_fabric']}")
    print(f"  Warehouse history    : {result['history_rows']}")
    print(f"  Escrows              : {result['escrows']}")
    print(f"  Manifest             : {result['manifest']}")


if __name__ == "__main__":
    main()
