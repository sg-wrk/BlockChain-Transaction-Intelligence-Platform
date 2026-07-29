# API Reference

## Base URL

```
http://localhost:8000
```

---

## Authentication

Currently, no authentication is required for local development. In production, add Bearer token support to all endpoints.

---

## Audience Values

Canonical audience values for role-based responses:

| Audience | Purpose | Detail Level |
|----------|---------|---------------|
| `compliance_officer` | Regulatory oversight | Full operational detail (rules, evidence, regulatory refs) |
| `relationship_manager` | Customer relationship | Customer-impact view (restricted rule/evidence detail) |
| `internal_auditor` | Process verification | Process and traceability focus (customer PII minimized) |
| `fca_examiner` | Regulatory examination | Controls-focused, evidence-driven regulatory view |

**Backward-Compatible Aliases:**
- `external_auditor` → `internal_auditor`
- `auditor` → `internal_auditor`

---

## Unified Investigation Endpoint (Phase 10)

### POST /api/investigations/{tx_hash}

**Purpose:** Complete investigation context in a single atomic call.

**Before Phase 10:** Frontend made 5+ separate API calls (transactions, rules, customer, narratives, anomalies).  
**After Phase 10:** One endpoint returns everything at once.

### Request

```http
POST /api/investigations/0xseed002
Content-Type: application/json

{
  "audience": "compliance_officer",
  "date_from": "2024-01-01",
  "date_to": "2024-01-31",
  "history_days": 30
}
```

### Path Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `tx_hash` | string | Yes | Transaction hash (e.g., `0xseed002`, `0xabcd1234...`) |

### Query Parameters (Alternative to Body)

```http
POST /api/investigations/0xseed002?audience=compliance_officer&history_days=30
```

### Request Body

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `audience` | string | `compliance_officer` | Who is viewing (compliance_officer, relationship_manager, internal_auditor, fca_examiner) |
| `date_from` | string (ISO 8601) | 30 days ago | Start date for history window |
| `date_to` | string (ISO 8601) | Today | End date for history window |
| `history_days` | integer | 30 | Alternative to date_from/date_to; look back N days |

### Response (200 OK)

```json
{
  "lookup_hash": "0xseed002",
  "query_timestamp": "2024-01-20T15:30:00Z",
  "investigation": {
    "transaction": {
      "hash": "0xabc...",
      "timestamp": "2024-01-20T15:30:00Z",
      "amount": 499000,
      "method": "withdraw(uint256)",
      "method_id": "0x2e1a7d4d",
      "method_signature": "withdraw(uint256)",
      "wallet": "0x1234...",
      "to_address": "0x5678...",
      "counterparty": {
        "wallet": "0x5678...",
        "name": "SWIFT Gateway",
        "type": "external"
      },
      "token": "GBPT",
      "network": "Hyperledger Fabric",
      "block_number": 19283000,
      "block_timestamp": "2024-01-20T15:30:00Z",
      "settlement_reference": "SET-2026-0120-0002"
    },
    
    "customer": {
      "id": "c001",
      "name": "ABC Bank",
      "kyc_status": "Verified",
      "risk_tier": "Medium",
      "segment": "Commercial",
      "relationship_manager": "Priya Nair",
      "expected_daily_limit": 5000000,
      "expected_activity_hours": "09:00-17:00 GMT"
    },
    
    "transaction_risk": {
      "score": 45,
      "level": "Monitor",
      "triggered_rules": ["R-01", "R-05"],
      "explanation": "Off-hours transaction + unrecognised oracle"
    },
    
    "behaviour_risk": {
      "score": 35,
      "level": "Monitor",
      "triggered_rules": ["R-03"],
      "explanation": "Cycling pattern detected in history"
    },
    
    "customer_risk": {
      "score": 42,
      "level": "Monitor",
      "factors": {
        "alert_rate": 0.15,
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
    
    "triggered_rules": [
      {
        "code": "R-01",
        "name": "Off-Hours Activity",
        "severity": "HIGH",
        "score": 30,
        "evidence": {"transaction_hour": 15, "expected_window": "09:00-17:00"}
      }
    ],
    
    "recommendations": [
      {
        "action": "Monitor",
        "reason": "Behaviour matches customer profile",
        "audience": "compliance_officer"
      }
    ],
    
    "historical_transactions": [
      {
        "hash": "0xdef...",
        "datetime": "2024-01-20T09:45:00Z",
        "amount": 450,
        "source": "same_day"
      }
    ]
  },
  
  "narrative": {
    "tx_hash": "0xseed002",
    "audience": "compliance_officer",
    "text": "Transaction from ABC Bank for 499,000 GBPT detected off-hours activity and cycling pattern...",
    "mode": "ai",
    "cached": true,
    "generated_at": "2024-01-20T15:30:00Z"
  },
  
  "audience": "compliance_officer",
  "audience_profile": { /* Canonical profile config */ },
  "cached": false,
  "warehouse": {
    "status": "connected",
    "mode": "postgres",
    "records": 1247
  }
}
```

### Error Responses

**400 Bad Request** — Invalid query parameters
```json
{"detail": "Invalid audience value: unknown"}
```

**404 Not Found** — Transaction not found
```json
{"detail": "Transaction 0xnotfound not found in warehouse"}
```

**503 Service Unavailable** — Warehouse offline
```json
{"detail": "Warehouse unavailable; using offline mode"}
```

---

## Legacy Endpoints (Deprecated, Still Supported)

### GET /api/health

Returns service and warehouse health.

**Response:**
```json
{
  "status": "healthy",
  "phase": 10,
  "warehouse": {
    "status": "connected",
    "mode": "postgres",
    "migrations_applied": 8
  },
  "services": {
    "fabric": "available",
    "cache": "available"
  }
}
```

### GET /api/ai-status

Returns AI narrative service status.

**Response:**
```json
{
  "enabled": true,
  "provider": "gemini",
  "model": "gemini-2.0-flash",
  "status": "available",
  "cache_mode": "redis"
}
```

### POST /api/ingest

Triggers warehouse ingestion workflow.

**Request:**
```json
{
  "force_refresh": false,
  "date_range": {
    "from": "2024-01-01",
    "to": "2024-01-31"
  }
}
```

**Response:**
```json
{
  "status": "ingestion_started",
  "job_id": "ingest-2024-01-20-153000",
  "estimated_duration_seconds": 120
}
```

### GET /api/transactions/{tx_hash}

Returns legacy flat intelligence payload for one transaction.

**Response:**
```json
{
  "hash": "0xabc...",
  "decoded": { /* Decoded transaction */ },
  "enriched": { /* Enriched with customer context */ },
  "triggered_rules": [ /* All triggered rules */ ],
  "transaction_risk": 45,
  "behaviour_risk": 35,
  "customer_risk": 42,
  "overall_investigation_risk": 40,
  "risk_score": 40,
  "risk_level": "Monitor",
  "summary": "..."
}
```

### POST /api/narratives

Creates or returns cached audience-aware narrative.

**Request:**
```json
{
  "tx_hash": "0xseed002",
  "audience": "compliance_officer"
}
```

**Response:**
```json
{
  "tx_hash": "0xseed002",
  "audience": "compliance_officer",
  "audience_profile": { /* Profile config */ },
  "risk_level": "Monitor",
  "risk_score": 40,
  "narrative": "Transaction from ABC Bank detected cycling pattern...",
  "cached": true,
  "generated_at": "2024-01-20T15:30:00Z"
}
```

### GET /api/anomalies

Returns persisted high-risk anomaly list.

**Response:**
```json
{
  "items": [
    {
      "hash": "0x123...",
      "scenario_hash": "0xseed001",
      "summary": "High-value off-hours transfer",
      "risk_score": 75,
      "risk_level": "Immediate Investigation"
    }
  ]
}
```

### GET /api/audience-profiles

Returns available audience profiles and default.

**Response:**
```json
{
  "default_audience": "compliance_officer",
  "audiences": [
    {
      "id": "compliance_officer",
      "name": "Compliance Officer",
      "description": "Full operational detail",
      "visibility_level": "full"
    },
    {
      "id": "relationship_manager",
      "name": "Relationship Manager",
      "description": "Customer-impact view",
      "visibility_level": "restricted"
    }
  ]
}
```

### GET /api/reports/{client_id}

Returns report dataset in JSON form.

**Query Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `days` | integer | 30 | Number of days to include |
| `audience` | string | `compliance_officer` | Report audience |

**Response:**
```json
{
  "client_id": "c001",
  "audience": "compliance_officer",
  "days": 30,
  "warehouse_mode": "postgres",
  "record_count": 147,
  "records": [
    {
      "hash": "0x...",
      "timestamp": "2024-01-20T15:30:00Z",
      "amount": 499000,
      "risk_level": "Monitor",
      "method": "withdraw"
    }
  ]
}
```

### GET /api/reports/{client_id}/pdf

Returns audience-aware PDF report (binary download).

**Query Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `days` | integer | 30 | Number of days to include |
| `audience` | string | `compliance_officer` | Report audience |

**Response:**
```
Content-Type: application/pdf
Content-Disposition: attachment; filename="report-c001-2024-01-20.pdf"

[PDF binary data]
```

---

## Error Model

All errors follow FastAPI HTTP exception format:

```json
{
  "detail": "Error message describing what went wrong"
}
```

### Common Error Codes

| Code | Scenario |
|------|----------|
| 400 | Invalid query parameters or request body |
| 404 | Transaction or resource not found |
| 422 | Validation error in request |
| 503 | Warehouse or external service unavailable |

---

## Response Codes

| Code | Meaning |
|------|---------|
| 200 | Success |
| 201 | Created (for POST creating new resources) |
| 204 | No content |
| 400 | Bad request (client error) |
| 404 | Not found |
| 422 | Validation error |
| 500 | Internal server error |
| 503 | Service unavailable |

---

## Caching

### Narrative Caching

- **Key Pattern:** `narrative:{tx_hash}:{audience}`
- **TTL:** Configurable via `CACHE_TTL` environment variable (default: 1 hour)
- **Backend:** Redis (or in-memory if unavailable)

**Example:**
```
GET http://localhost:8000/api/investigations/0xseed002?audience=compliance_officer
Response: { "cached": true, "generated_at": "..." }
```

### Cache Invalidation

Cache is invalidated when:
- Data is updated in warehouse
- Rule engine is reconfigured
- Customer profile changes

Manual invalidation:
```bash
# Flush all narrative cache
redis-cli FLUSHDB

# Or specific key
redis-cli DEL narrative:0xseed002:compliance_officer
```

---

## Rate Limiting

Currently, no rate limiting is enforced. In production, add per-user/per-IP rate limits.

**Recommended:** 100 requests/minute per client.

---

## Pagination

List endpoints (`/api/anomalies`, `/api/reports/{client_id}`) support pagination:

```http
GET /api/anomalies?page=2&per_page=50
```

**Response:**
```json
{
  "items": [ /* items */ ],
  "page": 2,
  "per_page": 50,
  "total": 247,
  "pages": 5
}
```

---

## Performance Tips

### Single vs. Multiple Calls

**❌ Old Way (5+ calls, 50–70% overhead):**
```javascript
const tx = await fetch('/api/transactions/0xseed002');
const rules = await fetch('/api/transactions/0xseed002/rules');
const customer = await fetch('/api/customers/c001');
const narrative = await fetch('/api/narratives', {...});
const anomalies = await fetch('/api/anomalies');
```

**✅ New Way (1 call, atomic):**
```javascript
const investigation = await fetch('/api/investigations/0xseed002', {
  method: 'POST',
  body: JSON.stringify({ audience: 'compliance_officer' })
});
```

### Caching Strategy

```javascript
// First request: generates narrative (~2–5 seconds)
POST /api/investigations/0xseed002?audience=compliance_officer
Response: { "cached": false, "generated_at": "2024-01-20T15:30:01Z" }

// Subsequent requests: cached (~500ms)
POST /api/investigations/0xseed002?audience=compliance_officer
Response: { "cached": true, "generated_at": "2024-01-20T15:30:01Z" }
```

---

## Related Documentation

- [01-ARCHITECTURE.md](01-ARCHITECTURE.md) — System design and pipeline
- [03-DATA-MODEL.md](03-DATA-MODEL.md) — Data structures and schemas
- [02-RULES-AND-RISK.md](02-RULES-AND-RISK.md) — Risk scoring model
- [README.md](../README.md) — Quick start guide

---

**Status:** ✅ Complete  
**Last Updated:** July 2026  
**Phase:** 10 (Unified Investigation Endpoint)
