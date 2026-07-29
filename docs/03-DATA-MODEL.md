# Data Model and Customer History

## Core Database Tables

### transactions
Normalized transaction intelligence record.

```sql
CREATE TABLE transactions (
  hash TEXT PRIMARY KEY,
  timestamp TIMESTAMPTZ,
  decoded_json JSONB,              -- Decoded transaction details
  enriched_json JSONB,             -- Enriched with customer context
  risk_score INT,
  risk_level VARCHAR,
  created_at TIMESTAMPTZ DEFAULT NOW()
);
```

### rule_evaluations
One row per rule evaluation per transaction.

```sql
CREATE TABLE rule_evaluations (
  id SERIAL PRIMARY KEY,
  tx_hash TEXT REFERENCES transactions(hash),
  rule_code VARCHAR,               -- R-01, R-02, etc.
  triggered BOOLEAN,
  score INT,
  severity VARCHAR,                -- LOW, MEDIUM, HIGH, CRITICAL
  evidence_json JSONB,
  evaluated_at TIMESTAMPTZ
);
```

### clients
Client profile and expected behavior controls.

```sql
CREATE TABLE clients (
  id TEXT PRIMARY KEY,
  name TEXT,
  kyc_status VARCHAR,
  kyc_verified_date DATE,
  risk_tier VARCHAR,
  segment VARCHAR,
  relationship_manager TEXT,
  wallet_address TEXT,             -- NEW: On-chain wallet
  token VARCHAR,                   -- NEW: Settlement token
  expected_daily_limit NUMERIC,
  expected_activity_hours VARCHAR,
  created_at TIMESTAMPTZ
);
```

### oracle_registry
Approved oracle addresses and metadata.

```sql
CREATE TABLE oracle_registry (
  address TEXT PRIMARY KEY,
  name TEXT,
  category VARCHAR,                -- oracle, exchange, bridge, etc.
  is_approved BOOLEAN DEFAULT true,
  added_at TIMESTAMPTZ
);
```

### narratives
Generated narratives by audience.

```sql
CREATE TABLE narratives (
  id SERIAL PRIMARY KEY,
  tx_hash TEXT REFERENCES transactions(hash),
  audience VARCHAR,
  narrative_json JSONB,
  cached BOOLEAN,
  generated_at TIMESTAMPTZ,
  expires_at TIMESTAMPTZ
);
```

### audit_events
End-to-end processing trail (encrypted).

```sql
CREATE TABLE audit_events (
  id SERIAL PRIMARY KEY,
  tx_hash TEXT,
  stage VARCHAR,                   -- decode, enrich, detect, narrate, persist
  status VARCHAR,                  -- success, warning, error
  details_json JSONB,
  created_at TIMESTAMPTZ
);
```

---

## Traceability Rule

Every displayed finding must map to:

1. **Source Transaction Hash** — Unique identifier for the transaction being investigated
2. **Triggered Rule with Evidence** — Which rule(s) fired and what data triggered them
3. **Risk Score Contribution** — How much this rule contributed to the overall risk
4. **Narrative Generated** — How the AI explained these facts to the user

**Example Trace:**

```
Finding: "Transaction scored 45, behaviour pattern detected"
  ├─ TX Hash: 0xabc123...
  ├─ Rule: R-03 (Multi-Tx Cycling)
  │  └─ Evidence: 3 transactions with cycling pattern in 30-day window
  ├─ Score Contribution: 30 points → Monitor level
  └─ Narrative: "Customer behaviour shows cycling pattern (3 instances in 30 days)"
```

---

## Investigation Context Data Contract

### Request

```
POST /api/investigations/{tx_hash}?audience=compliance_officer
```

### Response Schema

```python
{
  "investigation": {
    # Transaction Details
    "lookup_hash": "0xabc...",
    "query_timestamp": "2024-01-20T15:30:00Z",
    
    "transaction": {
      "hash": "0xabc...",
      "timestamp": "2024-01-20T15:30:00Z",
      "amount": 1100,
      
      # NEW: On-Chain Fields (Phase 23-A)
      "method": "transfer",
      "method_id": "0xa9059cbb",
      "method_signature": "transfer(address,uint256)",
      "wallet": "0x1234...",
      "to_address": "0x5678...",
      "counterparty": {
        "wallet": "0x5678...",
        "name": "Oracle-A",
        "type": "customer"
      },
      "token": "USDT",
      "network": "ethereum",
      "block_number": 19283000,
      "block_timestamp": "2024-01-20T15:30:00Z",
      "settlement_reference": "PO-20240120-001"
    },
    
    "customer": {
      "client_id": "CLIENT-001",
      "name": "Acme Corp",
      "tier": "gold",
      "kyc_status": "Verified",
      "expected_daily_limit": 10000,
      "expected_activity_hours": "09:00-17:00"
    },
    
    "transaction_risk": { /* Four-score model */ },
    "behaviour_risk": { /* See 02-RULES-AND-RISK.md */ },
    "customer_risk": { /* Four-score model */ },
    "overall_investigation_risk": { /* Weighted composite */ },
    
    # Historical Transactions (Merged)
    "historical_transactions": [
      {
        "hash": "0xdef...",
        "datetime": "2024-01-20T09:45:00Z",
        "amount": 450,
        "pattern": "cycling",
        "source": "same_day",
        "method": "transfer"
      },
      # ... more transactions
    ],
    
    "triggered_rules": [ /* All triggered rules */ ],
    "rule_execution_trace": [ /* Detailed evaluation trace */ ],
    "evidence": [ /* Supporting facts */ ],
    "recommendations": [ /* Audience-aware actions */ ],
    "timeline": [ /* Ordered investigation events */ ]
  },
  
  "narrative": {
    "tx_hash": "0xabc...",
    "audience": "compliance_officer",
    "text": "Transaction from Acme Corp for $1,100 USDT detected cycling pattern...",
    "cached": true,
    "generated_at": "2024-01-20T15:30:00Z"
  },
  
  "audience": "compliance_officer",
  "audience_profile": { /* Profile configuration */ },
  "cached": false
}
```

---

## Customer History Merge Strategy

### The Problem

Warehouse ingestion runs once daily (end-of-day snapshot). During business hours, same-day transactions are invisible to rules, causing:
- ❌ Incomplete pattern detection
- ❌ Low risk scores
- ❌ Compliance gaps

**Example:** Customer makes transaction at 09:00 → warehouse snapshot hasn't run yet → investigation at 15:00 sees only the 15:00 transaction → cycling pattern missed.

### The Solution: Three-Source Merge

**HistoryBuilder Service** (`backend/app/core/history_builder.py`)

```python
class HistoryBuilder:
    """Merges transaction data from multiple sources into unified timeline."""
    
    def build(
        self,
        customer_id: str,
        current_tx: Dict,
        investigation_timestamp: datetime,
        date_from: date = None,
        date_to: date = None,
        history_days: int = 30
    ) -> List[TransactionRecord]:
        """
        Returns List[TransactionRecord] merged from:
        1. Warehouse Historical (before today 00:00)
        2. Same-Day Transactions (00:00 to investigation_timestamp)
        3. Current Transaction (the one being investigated)
        """
        
        # Query 1: Warehouse historical
        warehouse_history = self.warehouse_repo.query(
            customer_id,
            date_from=date_from or (today - timedelta(days=history_days)),
            date_to=today_start
        )
        
        # Query 2: Same-day transactions
        same_day = self.warehouse_repo.query(
            customer_id,
            date_from=today_start,
            date_to=investigation_timestamp
        )
        
        # Merge and deduplicate by hash
        merged = warehouse_history + same_day + [current_tx]
        deduplicated = self._deduplicate_by_hash(merged)
        
        # Sort chronologically
        sorted_records = sorted(deduplicated, key=lambda x: x.datetime)
        
        return sorted_records
    
    def _deduplicate_by_hash(self, records: List) -> List:
        """Remove duplicates: first occurrence wins."""
        seen = {}
        for record in records:
            for hash_variant in [record.hash, record.transaction_id, record.scenario_hash]:
                if hash_variant not in seen:
                    seen[hash_variant] = record
        return list(seen.values())
```

### Data Flow Diagram

```
┌──────────────────────────────────────────────────┐
│  Investigation at 15:30 on 2024-01-20           │
└──────────────────────────────────────────────────┘
                    │
        ┌───────────┼───────────┐
        ▼           ▼           ▼
  ┌─────────┐ ┌─────────┐ ┌─────────┐
  │Warehouse│ │Same-Day │ │ Current │
  │Historical   (Incremental)  TX    │
  │30 days  │ │ tx_time │ │         │
  └─────────┘ └─────────┘ └─────────┘
        │           │           │
        └───────────┼───────────┘
                    ▼
        ┌──────────────────────┐
        │  HistoryBuilder      │
        │  .merge()            │
        │  .deduplicate()      │
        │  .sort()             │
        └──────────────────────┘
                    ▼
        ┌──────────────────────┐
        │ List[TransactionRecord]
        │ ✅ TX001, TX002, ..., TX007
        │ (Complete timeline, same-day incl.)
        └──────────────────────┘
                    ▼
        ┌──────────────────────┐
        │ Contextual Rules     │
        │ (against full history)
        └──────────────────────┘
                    ▼
        ┌──────────────────────┐
        │ Accurate Risk Score  │
        └──────────────────────┘
```

### Architecture: Three Components

#### 1. HistoryBuilder Service
**Purpose:** Merges transaction data from multiple sources

**Inputs:**
- Warehouse Historical: Transactions loaded by daily ingestion (before today 00:00)
- Same-Day Transactions: Transactions from 00:00 to investigation_timestamp
- Current Transaction: The transaction being investigated

**Outputs:** `List[TransactionRecord]` sorted chronologically, each with `source` attribution

**Key Properties:**
- Uses ISO 8601 datetime strings (lexicographic sorting works)
- Each record tagged with `source` (warehouse_history, same_day, or current)
- No database queries during sorting (all in-memory)

#### 2. History Builder Engine
**Purpose:** Bridge between HistoryBuilder and legacy RuleEngine

```python
def build_merged_transaction_history(...) -> List[TransactionRecord]:
    """Calls HistoryBuilder.build() to fetch and merge"""

def build_history_context_from_records(
    records: List[TransactionRecord],
    ...
) -> Dict:
    """Converts transaction records to legacy history_context dict"""
    return {
        "transaction_count": len(records),
        "total_amount": sum(...),
        "cycling_count": count_pattern(records, "cycling"),
        "recon_breaks": count_pattern(records, "recon_break"),
        "off_hours_ratio": compute_ratio(...),
        "merged_sources": list(set(r.source for r in records))
    }
```

#### 3. Pipeline Integration

```python
if should_run_history_check:
    # Step 1: Build merged history
    merged_records = build_merged_transaction_history(
        customer_id, current_tx, investigation_timestamp, history_days=30
    )
    
    # Step 2: Convert to legacy format
    history_context = build_history_context_from_records(
        merged_records, current_tx, client
    )
    
    # Step 3: Run contextual rules
    contextual_rules = rule_engine.evaluate_contextual_rules(
        decoded, history_context
    )
```

### Benefits

- ✅ Complete timeline (includes same-day transactions)
- ✅ Accurate pattern detection (no data gaps)
- ✅ Automatic deduplication (no manual logic)
- ✅ Source attribution (audit trail)
- ✅ Testability (easy to mock)
- ✅ Clear data flow (explicit composition)

---

## Audience-Aware Visibility and Reporting

### Canonical Audience Profiles

| Audience | Purpose | Visibility |
|----------|---------|-----------|
| `compliance_officer` | Regulatory oversight | Full operational detail (rules, evidence, regulatory refs) |
| `relationship_manager` | Customer relationship | Customer-impact view (restricted rule/evidence detail) |
| `internal_auditor` | Process verification | Process and traceability focus (customer PII minimized) |
| `fca_examiner` | Regulatory examination | Controls-focused, evidence-driven regulatory view |

### Report Templates (Profile-Specific)

Each audience gets a role-specific report structure:

```
Compliance Officer Report:
├─ Transaction Summary (all fields)
├─ Rule Evaluation Trace (detailed)
├─ Risk Breakdown (transparent)
├─ Evidence (complete)
└─ Audit References

Relationship Manager Report:
├─ Customer Impact Summary
├─ Transaction Details (sanitized)
├─ Risk Level (high-level only)
└─ Next Steps

Internal Auditor Report:
├─ Processing Timeline
├─ Data Sources
├─ Rule Evaluations (process view)
└─ Audit Trail
```

---

## On-Chain Data Enhancements (Phase 23)

### Phase A: Data Model Foundation

**New Fields in Sample Data:**

```json
{
  "customers": [
    {
      "id": "c001",
      "wallet_address": "0x9f2a1c4b...",
      "token": "GBPT",
      "network": "Hyperledger Fabric"
    }
  ],
  "transactions": [
    {
      "id": "0xseed002",
      "method": "withdraw(uint256)",
      "method_id": "0x2e1a7d4d",
      "from_wallet": "0x9f2a1c4b...",
      "to_address": "0xda1a0f5e...",
      "token": "GBPT",
      "network": "Hyperledger Fabric",
      "block_number": 12345,
      "block_timestamp": 1690128600,
      "settlement_reference": "SET-2026-0723-0002"
    }
  ]
}
```

### Phase B: Backend Decode & Enrichment

**Decoder Module:** Extracts contract methods from calldata

```python
class ContractDecoder:
    def decode_method(self, calldata: str) -> Dict:
        """Extract method signature from calldata hex"""
        # Method selector: first 4 bytes
        method_id = calldata[:10]
        
        if method_id == "0x2e1a7d4d":
            return {
                "method": "withdraw",
                "method_id": "0x2e1a7d4d",
                "method_signature": "withdraw(uint256)",
                "decoded_params": {"amount": "..."}
            }
```

**Enricher Module:** Adds counterparty context

```python
class Enricher:
    def enrich_transaction(self, decoded: Dict) -> Dict:
        """Add wallet → customer resolution"""
        to_customer = self.resolve_customer_by_wallet(decoded["to_address"])
        
        return {
            ...decoded,
            "counterparty": {
                "wallet_address": decoded["to_address"],
                "name": to_customer["name"],
                "type": "customer" if to_customer else "external"
            }
        }
```

### Phase C: Narrative Templates

AI narratives now include:
- Contract method name (not "transfer", but "withdraw(uint256)")
- Token symbol (GBPT, not generic "token")
- Network name (Hyperledger Fabric, not "ledger")
- Settlement reference (for audit trail)

### Phase D: Dashboard Binding

- ✅ 4 independent risk scores displayed
- ✅ Method column in transaction table
- ✅ On-chain context tab with network, token, block info
- ✅ Settlement reference hyperlinked

### Phase E: PDF Reports & Audit Trail

- ✅ Method signatures in PDF
- ✅ Settlement references for audit
- ✅ Encrypted audit logs (backend/app/core/audit.py)
- ✅ Block-level traceability

---

## Performance Characteristics

### Query Load per Investigation

1. Current transaction resolution: 1 query
2. Historical warehouse (30 days): 1 query
3. Same-day transactions: 1 query
4. Ledger reconciliation: 1 query
**Total: ~4 targeted queries** (incremental, not full blockchain scans)

### Memory Usage

- TransactionRecord: ~500 bytes each
- Typical 30-day window: 50–100 transactions = 25–50 KB
- Well within API response budgets

### Sorting Performance

- In-memory ISO 8601 string sort: O(n log n)
- Typical 100 transactions: <1ms
- No network latency

---

## Related Documentation

- [01-ARCHITECTURE.md](01-ARCHITECTURE.md) — System design and customer history integration
- [02-RULES-AND-RISK.md](02-RULES-AND-RISK.md) — Four risk scores and rule engine
- [04-API-REFERENCE.md](04-API-REFERENCE.md) — API schemas with on-chain fields
- [05-SETUP-AND-OPERATIONS.md](05-SETUP-AND-OPERATIONS.md) — Environment configuration

---

**Status:** ✅ Complete  
**Last Updated:** July 2026  
**Coverage:** Core schema, customer history merge, on-chain enhancements (Phases A–E)
