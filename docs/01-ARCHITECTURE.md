# System Architecture

## Core Principles

1. **Deterministic findings first, AI explanation second** — Rule engine output is immutable downstream
2. **Every dashboard insight must map to auditable evidence** in storage
3. **API layer is mandatory** for all user interactions
4. **Audience profiles govern visibility, terminology, recommendations, and report structure** across backend, frontend, and AI

---

## Delivery Phases

### Phase 1: Documentation
- Architecture, data model, rulebook, API contract
- Enable new contributors to understand full flow without reading source code

### Phase 2: Project Structure
- Backend, frontend, infrastructure, sample data, tests, prompts
- Add `.env.example` and startup scripts for reproducibility

### Phase 3: Local Infrastructure
- Docker Compose stack with Hyperledger Fabric, PostgreSQL, Redis, backend, and frontend
- Single command deployment: `docker compose up -d`

### Phase 4: Data and Seeding
- Deterministic sample data and scenario transaction IDs
- Reusable seed workflow with 5+ demo scenarios

### Phase 5: Backend Implementation
- Hash lookup pipeline: decode → enrich → detect → narrate → persist
- Rule engine and risk scoring integrated

### Phase 6: Frontend Implementation
- Hash search UI, risk panel, triggered rules, narrative section, report actions
- Full user journey from hash to report

### Phase 7: Reliability and Validation
- Unit and integration tests, health checks, failure fallback
- Deterministic template fallback for AI unavailability

### Phase 8: Final Packaging
- README, quickstart, demo script, architecture documentation
- Beginner-friendly with free Gemini tier support

---

## Service Architecture

### Mandatory Service Chain

```
Browser
  ↓
React Dashboard (Frontend)
  ↓
FastAPI API Layer (Backend)
  ├─→ Rule Engine Service
  ├─→ AI Narrative Service
  ├─→ Investigation Context Builder
  ├─→ Decoder & Enricher
  └─→ Reports Generator
  ↓
Data Layer (PostgreSQL + optional BigQuery)
  ↓
DLT Layer (Hyperledger Fabric via REST gateway)
```

### Backend Modules

| Module | Purpose |
|--------|---------|
| `api` | HTTP endpoints for health, ingest, transactions, investigations, narratives, reports, profiles |
| `core.fabric_adapter` | HTTP interactions with Fabric gateway (offline fallback) |
| `core.decoder` | ABI/event decode into normalized transaction model |
| `core.enricher` | Client registry, oracle registry, ledger context enrichment |
| `core.rule_engine` | Deterministic rule evaluation + risk scoring (4 independent models) |
| `core.investigation_context_builder` | Builds unified investigation context contract |
| `core.history_builder` | Merges warehouse + same-day transactions into unified timeline |
| `core.recommendation_engine` | Deterministic audience-aware recommendation wording |
| `core.audience_profiles` | Canonical audience profiles and visibility configuration |
| `core.narrator` | Audience-aware narrative generation with strict guardrails |
| `core.reports` | Audience-aware 30-day report generation and PDF export |

---

## Core Runtime Flow

### Step-by-Step Investigation Pipeline

```
1. User searches transaction hash via dashboard
   ↓
2. Backend receives POST /api/investigations/{tx_hash}?audience=compliance_officer
   ↓
3. Fabric adapter fetches transaction and receipt from blockchain
   ↓
4. Decoder normalizes payload and events into canonical format
   ↓
5. Enricher adds client profile and ledger context
   ↓
6. Rule engine evaluates 8 deterministic rules:
   - Base Rules (immediate transaction characteristics)
   - Contextual Rules (patterns against merged transaction history)
   ↓
7. Four independent risk scores calculated:
   - Transaction Risk (base rules only)
   - Behaviour Risk (contextual patterns)
   - Customer Risk (profile + investigation history)
   - Overall Risk (weighted composite)
   ↓
8. Risk determined → history check applied if needed
   ↓
9. AI narrative service generates role-specific narrative:
   - Receives only: transaction facts + rules + evidence
   - Cannot modify: risk score, severity, or triggered rules
   ↓
10. Results persisted to PostgreSQL (warehouse)
    ↓
11. Cached in Redis (key: narrative:{tx_hash}:{audience})
    ↓
12. Dashboard renders: score, rules, evidence, narrative
```

---

## Data Contracts

### Investigation Context (Primary API Response)

```python
{
  "investigation": {
    "lookup_hash": "0xabc...",
    "query_timestamp": "2024-01-20T15:30:00Z",
    
    "transaction": {
      "hash": "0xabc...",
      "timestamp": "2024-01-20T15:30:00Z",
      "amount": 1100,
      "method": "transfer",
      "method_id": "0xa9059cbb",
      "wallet": "0x1234...",
      "to_address": "0x5678...",
      "counterparty": {"wallet": "0x5678...", "name": "Oracle-A"},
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
      "expected_daily_limit": 10000,
      "expected_activity_hours": "09:00-17:00"
    },
    
    "transaction_risk": {
      "score": 45,
      "level": "Monitor",
      "triggered_rules": [
        {"code": "R-01", "name": "Off-Hours Activity", "score": 30},
        {"code": "R-05", "name": "Unrecognised Oracle", "score": 35}
      ]
    },
    
    "behaviour_risk": {
      "score": 35,
      "level": "Monitor",
      "triggered_rules": [
        {"code": "R-03", "name": "Multi-Tx Cycling", "score": 30}
      ]
    },
    
    "customer_risk": {
      "score": 42,
      "level": "Monitor",
      "factors": {
        "alert_rate": 0.15,
        "recon_breaks": 0.08,
        "off_hours_ratio": 0.20
      }
    },
    
    "overall_investigation_risk": {
      "score": 40,
      "level": "Monitor",
      "breakdown": [
        {"type": "transaction", "score": 45, "weight": 0.40},
        {"type": "behaviour", "score": 35, "weight": 0.35},
        {"type": "customer", "score": 42, "weight": 0.25}
      ]
    },
    
    "historical_transactions": [
      {
        "hash": "0xdef...",
        "datetime": "2024-01-20T09:45:00Z",
        "amount": 450,
        "pattern": "cycling",
        "source": "same_day"
      }
    ],
    
    "triggered_rules": [ /* all triggered rules */ ],
    "rule_execution_trace": [ /* detailed evaluation trace */ ],
    "evidence": [ /* supporting facts */ ],
    
    "recommendations": [
      {
        "action": "Monitor",
        "reason": "Behaviour matches customer profile. No immediate escalation needed.",
        "audience": "compliance_officer"
      }
    ],
    
    "timeline": [ /* ordered investigation events */ ]
  },
  
  "narrative": {
    "tx_hash": "0xabc...",
    "audience": "compliance_officer",
    "text": "Transaction from Acme Corp for $1,100 USDT detected cycling pattern...",
    "cached": true,
    "generated_at": "2024-01-20T15:30:00Z"
  },
  
  "audience": "compliance_officer",
  "audience_profile": { /* profile config */ },
  "cached": false
}
```

---

## Data Model

### Core Database Tables

| Table | Purpose |
|-------|---------|
| `transactions` | Normalized transaction intelligence record |
| `rule_evaluations` | One row per rule evaluation per transaction |
| `clients` | Client profile and expected behavior controls |
| `oracle_registry` | Approved oracle addresses and metadata |
| `narratives` | Generated narratives by audience |
| `audit_events` | End-to-end processing trail (encrypted) |

### Traceability Rule

Each displayed finding must map to:
1. Source transaction hash
2. Triggered rule with evidence payload
3. Final risk score contribution
4. Narrative generated from those facts

---

## Customer History Merge Strategy

### The Problem
Warehouse ingestion runs once daily (end-of-day snapshot). During business hours, same-day transactions are invisible to rules, causing incomplete pattern detection.

### The Solution: Three-Source Merge

```
┌─────────────────────────────────────────────────┐
│  Investigation at 15:30 on 2024-01-20          │
└─────────────────────────────────────────────────┘
          │
          ├─→ Query 1: Warehouse Historical (before 2024-01-20 00:00)
          │   Result: [TX001, TX002, TX003] (30-day window)
          │
          ├─→ Query 2: Same-Day Transactions (2024-01-20 00:00-15:30)
          │   Result: [TX004, TX005, TX006]
          │
          └─→ Query 3: Current Transaction
              Result: [TX007]

HistoryBuilder.build()
  ├─ Merge all sources
  ├─ Deduplicate by hash
  └─ Sort chronologically

Output: [TX001, TX002, TX003, TX004, TX005, TX006, TX007]
        ↓
Contextual Rules evaluate against complete timeline
        ↓
Accurate risk scores with complete data
```

### Architecture

**HistoryBuilder Service** (`backend/app/core/history_builder.py`)
- Merges warehouse historical, same-day transactions, and current transaction
- Deduplicates by hash (warehouse takes precedence)
- Returns sorted `List[TransactionRecord]` with source attribution

**History Builder Engine** (`backend/app/core/history_builder_engine.py`)
- Converts merged records to legacy `history_context` dict
- Computes aggregate statistics for RuleEngine compatibility

**Pipeline Integration**
```python
if should_run_history_check:
    merged_records = build_merged_transaction_history(
        customer_id, current_tx, investigation_timestamp, history_days=30
    )
    history_context = build_history_context_from_records(merged_records, ...)
    contextual_rules = rule_engine.evaluate_contextual_rules(decoded, history_context)
```

### Benefits

- ✅ Complete transaction timeline (includes same-day activity)
- ✅ Accurate pattern detection (no more missing transactions)
- ✅ Automatic deduplication (no manual logic)
- ✅ Source attribution (audit trail: warehouse/same_day/current)
- ✅ Separation of concerns (abstraction layer)
- ✅ Testability (easy to mock HistoryBuilder)

---

## Guardrails & Safety

### Rule Engine Immutability
- Rule engine output is immutable downstream
- AI receives only structured context and rule evidence
- AI cannot:
  - Invent facts
  - Change risk scores or triggered rules
  - Make speculative conclusions
  - Recommend account closure
  - Make unsupported SAR recommendations

### Audience Profile Enforcement
Audience profiles enforce visibility and terminology:
- `compliance_officer` — Full operational detail (rules, evidence, regulatory refs)
- `relationship_manager` — Customer-impact view (restricted rule/evidence detail)
- `internal_auditor` — Process and traceability focus (customer PII minimized)
- `fca_examiner` — Controls-focused, evidence-driven regulatory view

### Caching Strategy
- Redis key pattern: `narrative:{tx_hash}:{audience}`
- Cache TTL configurable via `CACHE_TTL` environment variable
- Auto-fallback to in-memory if Redis unavailable

---

## Reliability & Resilience

### Fallback Mechanisms

| Component | Fallback |
|-----------|----------|
| Fabric Gateway (unreachable) | Offline mode: use sample data |
| PostgreSQL (unreachable) | JSONL mode: write to files |
| Gemini API (unavailable) | Template narratives (deterministic) |
| Redis (unreachable) | No cache: compute fresh narratives |

### Smoke Tests & Health Checks

**Smoke Test Script** (`infrastructure/scripts/smoke-test.ps1`)
- End-to-end verification: backend → frontend → blockchain
- Tests hash lookup, rule execution, narrative generation, PDF export

**Restart Check Script** (`infrastructure/scripts/restart-check.ps1`)
- Verifies clean startup and service readiness
- Detects migration failures or DB connection issues

**Health Endpoints**
```
GET /api/health
GET /api/ai-status
```

---

## Performance Characteristics

### Query Load per Investigation
1. Current transaction resolution: 1 query
2. Historical warehouse (30 days): 1 query
3. Same-day transactions: 1 query
4. Ledger reconciliation: 1 query
**Total: ~4 targeted queries** (not full blockchain scans)

### Memory Usage
- TransactionRecord: ~500 bytes each
- Typical 30-day window: 50-100 transactions = 25-50 KB
- Well within API response budgets

### Caching Impact
- Cached narrative lookup: ~500ms
- Fresh Gemini generation: ~2–5 seconds
- Batch operations: Linear scaling (no exponential backoff)

---

## Cost Strategy

### Default Path
- Uses Google Gemini Flash free tier for narrative generation
- ~1 million input tokens/month (supports ~5,000 narratives)
- No credit card required

### Deterministic Fallback
- System auto-switches to template narratives if:
  - `GEMINI_API_KEY` not set
  - Gemini API unreachable
  - Rate limits exceeded
- Dashboard continues to work normally with deterministic narratives

---

## Future Enhancements

### Phase 10: Direct RuleEngine Integration
```python
class RuleEngine:
    def evaluate_contextual_rules_with_merged_history(
        self, 
        decoded, 
        merged_records: List[TransactionRecord]
    ) -> Tuple[List, List]:
        """Operate on merged records directly instead of legacy dict"""
```

### Phase 11: On-Chain Enhancements (PS-23)
- Direct method/token inference from decoded data
- On-chain settlement validation
- Network-specific enrichment

---

## Related Documentation

- [03-DATA-MODEL.md](03-DATA-MODEL.md) — Complete data model, customer history, on-chain fields
- [02-RULES-AND-RISK.md](02-RULES-AND-RISK.md) — Rulebook and 4-score risk model
- [04-API-REFERENCE.md](04-API-REFERENCE.md) — API endpoints and contracts
- [05-SETUP-AND-OPERATIONS.md](05-SETUP-AND-OPERATIONS.md) — Environment configuration and operations
- [README.md](../README.md) — Quick start and overview
- [SETUP.md](../SETUP.md) — Detailed setup instructions

---

**Status:** ✅ Complete  
**Last Updated:** July 2026  
**Phases:** 1–8 delivery complete, Phases 9–10+ roadmap documented
