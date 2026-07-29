# Phase 8: Auto-Generated API Documentation

Complete FastAPI endpoint reference with all methods, request/response schemas, authentication, error codes, and examples.

**Base URL:** `http://localhost:8000`  
**Swagger UI:** `http://localhost:8000/docs`  
**OpenAPI Spec:** `http://localhost:8000/openapi.json`

---

## Authentication

### API Key Authentication (Future Implementation)

```
Authorization: Bearer <api_key>
```

**Audiences (Role-Based Access):**
- `compliance_officer` — Full access, compliance-focused narratives
- `relationship_manager` — Customer-facing, tactful narratives
- `internal_auditor` — Audit-focused, evidence-driven narratives
- `fca_examiner` — Regulatory, formal narratives

---

## Health & Status

### GET /api/health

Service health check.

**Response:** 
```json
{
  "status": "ok",
  "timestamp": "2026-07-25T14:30:45.123Z",
  "version": "3.0.0",
  "services": {
    "postgres": "connected",
    "redis": "connected",
    "fabric_gateway": "connected",
    "ai": "ready"
  }
}
```

**Status Codes:**
- `200` — All services OK
- `503` — One or more services degraded

---

## Transactions & Investigations

### GET /api/transactions/{tx_hash}

Legacy transaction intelligence for a single hash (all audiences combined).

**Parameters:**
- `tx_hash` (path, required) — Transaction hash, e.g., `0xseed001`

**Response:**
```json
{
  "hash": "0xseed001",
  "timestamp": "2026-07-24T09:45:00Z",
  "decoded": {
    "method": "approve",
    "method_id": "0x095ea7b3",
    "from": "0xABC123...",
    "to": "0xDEF456...",
    "amount": 50000,
    "amount_hex": "0xc3500",
    "value": 0,
    "network": "Hyperledger Fabric",
    "token": "GBPT",
    "settlement_reference": "SETTLE_001"
  },
  "enriched": {
    "client_id": "CUST001",
    "client_name": "Acme Corp",
    "kyc_status": "verified",
    "risk_tier": "low",
    "expected_behaviour": {
      "hour_window": [9, 17],
      "avg_daily_volume": 100000,
      "expected_counterparties": ["BANK001"]
    },
    "oracle": {
      "status": "known",
      "entity_name": "Trusted Exchange A"
    },
    "ledger": {
      "status": "reconciled",
      "delta": 0
    }
  },
  "triggered_rules": [
    {
      "code": "R-01",
      "name": "Off-Hours Activity",
      "score": 30,
      "severity": "HIGH",
      "source": "current_tx",
      "evidence": {
        "hour": 9,
        "expected_window": [9, 17]
      }
    }
  ],
  "transaction_risk_score": 30,
  "transaction_risk_level": "Monitor",
  "behaviour_risk_score": 15,
  "behaviour_risk_level": "Record Only",
  "customer_risk_score": 8,
  "customer_risk_level": "Record Only",
  "overall_investigation_risk_score": 25,
  "overall_investigation_risk_level": "Monitor",
  "reconciliation": {
    "on_chain_total": 45000000,
    "off_chain_total": 45000000,
    "recon_delta": 0,
    "severity": "NONE"
  },
  "summary": "Low-risk routine transaction during business hours."
}
```

**Status Codes:**
- `200` — Transaction found
- `404` — Transaction not found
- `503` — Ledger unavailable (returns cached/sample data)

---

### POST /api/investigations/{tx_hash}

**Primary endpoint** — Complete investigation context with audience filtering, optional AI narrative, and warehouse write status.

**Parameters:**
- `tx_hash` (path, required) — Transaction hash
- `audience` (query, optional) — One of: `compliance_officer`, `relationship_manager`, `internal_auditor`, `fca_examiner`. Defaults to `compliance_officer`.
- `history_days` (query, optional) — Customer history window in days. Default: 30.
- `include_narrative` (query, optional) — Include AI narrative. Default: true.
- `use_cache` (query, optional) — Use Redis cache if available. Default: true.

**Request:**
```bash
POST /api/investigations/0xseed002?audience=compliance_officer&history_days=30
```

**Response:**
```json
{
  "audience": "compliance_officer",
  "available_audiences": [
    "compliance_officer",
    "relationship_manager",
    "internal_auditor",
    "fca_examiner"
  ],
  "audience_profile": {
    "id": "compliance_officer",
    "aliases": ["compliance", "officer"],
    "persona": "Direct, operational, evidence-driven compliance professional",
    "tone": "Professional, factual, action-oriented",
    "focus_areas": ["what happened", "control triggers", "proportionate actions"],
    "output_sections": [
      "Assessment",
      "Key findings",
      "Recommended actions"
    ]
  },
  "investigation": {
    "hash": "0xseed002",
    "timestamp": "2026-07-24T11:30:00Z",
    "status": "scored",
    "transaction": {
      "method": "withdraw",
      "method_id": "0x2e1a7d4d",
      "from": "0x...",
      "to": "0x...",
      "amount": 490000,
      "token": "GBPT",
      "network": "Hyperledger Fabric"
    },
    "customer": {
      "client_id": "CUST002",
      "name": "Beta Inc.",
      "kyc_status": "verified",
      "risk_tier": "medium",
      "segment": "SME"
    },
    "risks": {
      "transaction": {
        "score": 70,
        "level": "Immediate Investigation",
        "contributors": [
          {
            "rule": "R-02",
            "name": "Full-Balance Withdrawal",
            "score": 40,
            "severity": "CRITICAL"
          },
          {
            "rule": "R-01",
            "name": "Off-Hours Activity",
            "score": 30,
            "severity": "HIGH"
          }
        ]
      },
      "behaviour": {
        "score": 35,
        "level": "Monitor",
        "contributors": [
          {
            "factor": "cycling_pattern",
            "value": 2,
            "normalised": 0.40
          }
        ]
      },
      "customer": {
        "score": 46,
        "level": "High Review",
        "factors": [
          {
            "factor": "alert_rate",
            "weight": 0.30,
            "value": 0.12
          }
        ]
      },
      "overall": {
        "score": 52,
        "level": "High Review",
        "components": {
          "transaction_weight": 0.40,
          "behaviour_weight": 0.35,
          "customer_weight": 0.25
        }
      }
    },
    "rules": [
      {
        "code": "R-02",
        "name": "Full-Balance Withdrawal",
        "score": 40,
        "severity": "CRITICAL",
        "source": "current_tx",
        "fired": true,
        "evidence": {
          "amount": 490000,
          "balance": 500000,
          "threshold": 490000
        }
      },
      {
        "code": "R-01",
        "name": "Off-Hours Activity",
        "score": 30,
        "severity": "HIGH",
        "source": "current_tx",
        "fired": true,
        "evidence": {
          "hour": 3,
          "expected_window": [9, 17]
        }
      }
    ],
    "recommendations": [
      {
        "action": "Escalate Investigation",
        "rationale": "Immediate review required due to CRITICAL risk score",
        "severity": "CRITICAL",
        "audience_wording": "Recommend escalation to AML team for immediate investigation"
      },
      {
        "action": "Enhanced Due Diligence",
        "rationale": "Full-balance withdrawal warrants deeper verification",
        "severity": "HIGH",
        "audience_wording": "Perform enhanced due diligence on counterparty"
      }
    ],
    "timeline": [
      {
        "timestamp": "2026-07-22T14:15:00Z",
        "type": "transaction",
        "description": "Transfer of 100,000 GBPT",
        "amount": 100000
      },
      {
        "timestamp": "2026-07-24T11:30:00Z",
        "type": "transaction",
        "description": "Withdrawal of 490,000 GBPT",
        "amount": 490000
      }
    ],
    "reconciliation": {
      "on_chain_total": 45000000,
      "off_chain_total": 48000000,
      "recon_delta": 3000000,
      "delta_percentage": 6.67,
      "severity": "CRITICAL"
    }
  },
  "narrative": {
    "text": "This investigation reveals a withdrawal of 490,000 GBPT representing 98% of the customer's balance... [full narrative continues]",
    "sections": {
      "Assessment": "Full-balance withdrawal outside business hours",
      "Key findings": "2 critical triggers: R-02 (full-balance withdrawal) and R-01 (off-hours activity)",
      "Recommended actions": "Escalate to AML for immediate investigation"
    },
    "mode": "gemini_flash",
    "generated_at": "2026-07-25T14:30:45Z",
    "cached": false
  },
  "warehouse": {
    "written": true,
    "timestamp": "2026-07-25T14:30:46Z"
  },
  "metadata": {
    "version": "3.0.0",
    "generated_at": "2026-07-25T14:30:45Z",
    "latency_ms": 450
  }
}
```

**Status Codes:**
- `200` — Investigation complete
- `404` — Transaction not found
- `422` — Invalid audience or parameters
- `503` — Ledger unavailable (returns cached data if available)

---

### GET /api/audience-profiles

List all available audience profiles and their properties.

**Response:**
```json
{
  "default_audience": "compliance_officer",
  "profiles": [
    {
      "id": "compliance_officer",
      "aliases": ["compliance", "officer"],
      "persona": "Direct, operational, evidence-driven",
      "tone": "Professional, factual, action-oriented",
      "focus_areas": [
        "what happened",
        "control triggers",
        "proportionate actions"
      ],
      "output_sections": [
        "Assessment",
        "Key findings",
        "Recommended actions"
      ],
      "field_visibility": {
        "method": "visible",
        "wallet": "visible",
        "token": "visible",
        "settlement_reference": "visible",
        "customer_segment": "visible"
      }
    },
    {
      "id": "relationship_manager",
      "aliases": ["rm", "manager"],
      "persona": "Tactful, customer-focused",
      "tone": "Professional, plain-English, non-accusatory",
      "focus_areas": [
        "client impact",
        "how to ask for context",
        "next steps"
      ],
      "output_sections": [
        "What this means",
        "Client impact",
        "Suggested next step"
      ],
      "field_visibility": {
        "method": "hidden",
        "wallet": "visible",
        "token": "visible",
        "settlement_reference": "visible",
        "customer_segment": "hidden"
      }
    },
    {
      "id": "internal_auditor",
      "aliases": ["auditor", "audit"],
      "persona": "Precise, evidence-led, control-focused",
      "tone": "Formal, evidence-backed, control-oriented",
      "focus_areas": [
        "control mapping",
        "evidence trails",
        "reproducibility"
      ],
      "output_sections": [
        "Audit observation",
        "Evidence & control mapping",
        "Verification notes"
      ],
      "field_visibility": {
        "method": "visible",
        "wallet": "visible",
        "token": "visible",
        "settlement_reference": "visible",
        "customer_segment": "visible"
      }
    },
    {
      "id": "fca_examiner",
      "aliases": ["fca", "examiner", "regulator"],
      "persona": "Formal, regulatory, expectations-based",
      "tone": "Formal, regulatory, without legal conclusions",
      "focus_areas": [
        "regulatory exposure",
        "FCA expectations",
        "control adequacy"
      ],
      "output_sections": [
        "Regulatory summary",
        "Systems & controls assessment",
        "Regulatory considerations"
      ],
      "field_visibility": {
        "method": "visible",
        "wallet": "visible",
        "token": "visible",
        "settlement_reference": "visible",
        "customer_segment": "visible"
      }
    }
  ]
}
```

---

## Narratives & Explanations

### POST /api/narratives

Generate or retrieve a cached audience-aware narrative for a transaction.

**Request Body:**
```json
{
  "tx_hash": "0xseed002",
  "audience": "compliance_officer",
  "use_cache": true,
  "force_regenerate": false
}
```

**Response:**
```json
{
  "tx_hash": "0xseed002",
  "audience": "compliance_officer",
  "narrative": {
    "text": "Full narrative text generated by Gemini or fallback template",
    "sections": {
      "Assessment": "...",
      "Key findings": "...",
      "Recommended actions": "..."
    },
    "mode": "gemini_flash",
    "temperature": 0.2,
    "generated_at": "2026-07-25T14:30:45Z",
    "cached": true,
    "cache_expires_at": "2026-08-01T14:30:45Z"
  }
}
```

**Status Codes:**
- `200` — Narrative ready
- `400` — Invalid request
- `422` — Transaction not found

---

## Anomalies & Alerts

### GET /api/anomalies

Latest high and critical anomalies (flagged transactions).

**Query Parameters:**
- `limit` (optional) — Max results. Default: 50.
- `severity` (optional) — Filter by `HIGH`, `CRITICAL`, or both. Default: both.
- `since` (optional) — ISO timestamp. Return only anomalies after this time.

**Response:**
```json
{
  "count": 3,
  "anomalies": [
    {
      "hash": "0xseed004",
      "timestamp": "2026-07-24T15:00:00Z",
      "customer_id": "CUST004",
      "risk_score": 78,
      "risk_level": "Immediate Investigation",
      "triggered_rules": ["R-02", "R-04"],
      "summary": "Full-balance withdrawal + reconciliation break"
    },
    {
      "hash": "0xseed002",
      "timestamp": "2026-07-24T11:30:00Z",
      "customer_id": "CUST002",
      "risk_score": 52,
      "risk_level": "High Review",
      "triggered_rules": ["R-02", "R-01"],
      "summary": "Full-balance withdrawal outside business hours"
    }
  ]
}
```

---

## Data Ingestion & Warehouse

### POST /api/ingest

Run the complete analytics ingestion pipeline (rules + risk scoring) over all sample scenarios into the warehouse.

**Request Body (optional):**
```json
{
  "clear_prior": false,
  "only_scenarios": ["0xseed001", "0xseed002"]
}
```

**Response:**
```json
{
  "status": "completed",
  "ingested_count": 5,
  "timestamp": "2026-07-25T14:30:45Z",
  "results": [
    {
      "hash": "0xseed001",
      "status": "scored",
      "risk_score": 25,
      "rules_fired": 1
    },
    {
      "hash": "0xseed002",
      "status": "scored",
      "risk_score": 52,
      "rules_fired": 2
    }
  ]
}
```

---

## Reports & Export

### GET /api/reports/{client_id}

Generate a 30-day risk report for a customer (audience-aware).

**Parameters:**
- `client_id` (path, required) — Customer ID
- `audience` (query, optional) — Audience profile. Default: `compliance_officer`.
- `days` (query, optional) — Report window in days. Default: 30.

**Response:**
```json
{
  "client_id": "CUST001",
  "period": {
    "start": "2026-06-25T00:00:00Z",
    "end": "2026-07-25T23:59:59Z",
    "days": 30
  },
  "summary": {
    "total_transactions": 5,
    "high_risk_count": 2,
    "critical_risk_count": 1,
    "avg_risk_score": 38
  },
  "customer": {
    "name": "Acme Corp",
    "kyc_status": "verified",
    "segment": "Enterprise"
  },
  "transactions": [
    {
      "hash": "0xseed001",
      "timestamp": "2026-07-24T09:45:00Z",
      "amount": 50000,
      "risk_score": 25,
      "risk_level": "Monitor"
    }
  ],
  "recommendations": [
    "Monitor transaction volume trends",
    "Verify off-hours activity rationale"
  ],
  "generated_at": "2026-07-25T14:30:45Z"
}
```

---

### GET /api/reports/{client_id}/pdf

Export a 30-day report as a PDF file (audience-aware).

**Parameters:**
- Same as `/api/reports/{client_id}`

**Response:**
- `application/pdf` — PDF file download

---

## Error Handling

### Standard Error Response

```json
{
  "detail": "Transaction not found",
  "error_code": "TRANSACTION_NOT_FOUND",
  "status": 404,
  "timestamp": "2026-07-25T14:30:45Z"
}
```

### Common Error Codes

| Code | Status | Meaning |
|------|--------|---------|
| `INVALID_AUDIENCE` | 422 | Unknown audience profile |
| `TRANSACTION_NOT_FOUND` | 404 | Hash doesn't exist |
| `LEDGER_UNAVAILABLE` | 503 | Fabric gateway down (fallback data returned) |
| `WAREHOUSE_ERROR` | 500 | Database error |
| `AI_SERVICE_ERROR` | 500 | Gemini API error (fallback template used) |
| `INVALID_PARAMETERS` | 422 | Missing or invalid query params |
| `UNAUTHORIZED` | 401 | Authentication required |
| `FORBIDDEN` | 403 | Insufficient permissions for audience |

---

## Rate Limiting

**Current Limits (Development):**
- 1000 requests/minute per client
- 10 concurrent requests per client

**Future (Production):**
- Tiered limits based on API key tier
- Backoff: 60s between batches

---

## Caching Strategy

| Resource | Cache TTL | Storage |
|----------|-----------|---------|
| Narratives | 1 hour (3600s, configurable) | Redis |
| Investigations | 24 hours | Redis |
| Audience Profiles | Never | Memory |
| Anomalies | 1 hour | Redis |
| Reports | 12 hours | Redis |

---

## OpenAPI / Swagger

Full interactive API docs available at:
- **Swagger UI:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`
- **OpenAPI JSON:** `http://localhost:8000/openapi.json`

---

## Examples

### Example 1: Fetch Investigation (cURL)

```bash
curl -X POST "http://localhost:8000/api/investigations/0xseed002?audience=compliance_officer" \
  -H "Content-Type: application/json"
```

### Example 2: Get Narrative (Python)

```python
import requests

response = requests.post(
    "http://localhost:8000/api/narratives",
    json={
        "tx_hash": "0xseed002",
        "audience": "relationship_manager"
    }
)
narrative = response.json()["narrative"]["text"]
print(narrative)
```

### Example 3: Generate 30-Day Report (Node.js)

```javascript
const client_id = "CUST001";
const response = await fetch(
  `/api/reports/${client_id}?audience=internal_auditor&days=30`
);
const report = await response.json();
console.log(`${report.summary.high_risk_count} high-risk transactions`);
```

---

## Summary: API Endpoints ✅

| Method | Endpoint | Purpose |
|--------|----------|---------|
| `GET` | `/api/health` | Service status |
| `GET` | `/api/ai-status` | Active AI provider/model + usability |
| `POST` | `/api/ai/toggle` | Enable/disable Gemini at runtime |
| `POST` | `/api/ingest` | Run analytics pipeline |
| `GET` | `/api/transactions/{hash}` | Legacy transaction details |
| `POST` | `/api/narratives` | Generate/retrieve narrative |
| **POST** | **`/api/investigations/{tx_hash}`** | **Primary investigation endpoint** |
| `GET` | `/api/anomalies` | Latest anomalies |
| `GET` | `/api/fabric/status` | Fabric gateway health + DLT source |
| `POST` | `/api/fabric/toggle` | Switch live Fabric vs seed fallback |
| `GET` | `/api/audience-profiles` | List audience profiles |
| `GET` | `/api/reports/{client_id}` | 30-day report (JSON) |
| `POST` | `/api/customers/{client_id}/period-narrative` | Customer behaviour narrative (today/last_7/last_30/last_90) |
| `GET` | `/api/reports/{client_id}/pdf` | 30-day report (PDF) |

**Total Endpoints:** 14  
**Auto-Documented:** ✅ Yes (Swagger UI + ReDoc)  
**All methods, schemas, auth, and error codes:** ✅ Documented
