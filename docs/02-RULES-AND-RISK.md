# Rules and Risk Scoring

## Rulebook: 8 Deterministic Rules

| ID | Rule | Score | Severity | Detection Logic |
|---|---|---:|---|---|
| R-01 | Off-Hours Activity | 30 | HIGH | `tx.timestamp` outside expected activity window (default: 09:00–17:00) |
| R-02 | Full-Balance Withdrawal | 40 | CRITICAL | `amount >= 0.98 * client.balance` |
| R-03 | Multi-Tx Cycling | 30 | HIGH | `pattern == cycling` and history window contains at least 3 transactions with cycling pattern |
| R-04 | Reconciliation Break | 45 | CRITICAL | `pattern == recon_break` and at least one prior reconciliation break exists in history |
| R-05 | Unrecognised Oracle | 35 | HIGH | Target address not in approved oracle registry |
| R-06 | Near-Threshold Deposit | 10 | LOW | Deposit above 95% of daily limit |
| R-07 | Duplicate PO Reference | 20 | MEDIUM | Current transaction has duplicate PO flag and prior duplicate exists in history |
| R-08 | Mint Failure | 40 | CRITICAL | Off-chain deposit exists but mint missing or failed |

## Risk Thresholds

| Score Range | Level | Action |
|---|---|---|
| 0–19 | Record Only | Log event; no escalation |
| 20–39 | Monitor | Alert ops team; watch for patterns |
| 40–69 | High Review | Escalate for investigation; require evidence |
| 70–100 | Immediate Investigation | Escalate to compliance; hold transaction |

## False Positive Control

If enrichment contains **approved and documented business justification**, severity can be reduced but rule evidence is **never deleted**.

---

## Four Independent Risk Scores

### Architecture Overview

```
┌───────────────────────────────────────────────────────────────────────┐
│                      INVESTIGATION RISK MODEL                         │
│                                                                       │
│  ┌─────────────────────┐  ┌──────────────────────┐  ┌─────────────┐ │
│  │ TRANSACTION RISK    │  │  BEHAVIOUR RISK      │  │   CUSTOMER  │ │
│  │                     │  │                      │  │     RISK    │ │
│  │ Current TX only     │  │ Historical patterns  │  │  Profile &  │ │
│  │ (Base Rules)        │  │ (Contextual Rules)   │  │   History   │ │
│  │                     │  │                      │  │             │ │
│  │ 40% of score        │  │ 35% of score         │  │ 25% of score│ │
│  └─────────────────────┘  └──────────────────────┘  └─────────────┘ │
│           │                      │                       │           │
│           └──────────────────────┬───────────────────────┘           │
│                                  ↓                                   │
│                    OVERALL INVESTIGATION RISK                        │
│                    (Weighted Composite Score)                        │
│                                                                       │
└───────────────────────────────────────────────────────────────────────┘
```

### 1. Transaction Risk

**Definition:** Score based on current transaction characteristics only.

**Input:** Base rules (immediate transaction evaluation)

**Key Characteristics:**
- ✅ Immediate assessment (no history needed)
- ✅ Identifies obvious red flags
- ✅ Fast to compute (~100ms)
- ✅ Independent of customer profile
- ❌ May miss subtle patterns

**Output Example:**
```python
{
  "score": 45,
  "level": "Monitor",
  "triggered_rules": [
    {"code": "R-01", "name": "Off-Hours Activity", "score": 30},
    {"code": "R-05", "name": "Unrecognised Oracle", "score": 35}
  ],
  "explanation": "Transaction evaluated against 8 immediate characteristics. 2 rules triggered."
}
```

**Calculation:**
```
Sum scores of triggered rules
Cap at 100
Return level based on threshold (0-19: Record, 20-39: Monitor, 40-69: High, 70-100: Immediate)
```

### 2. Behaviour Risk

**Definition:** Score based on customer historical transaction patterns.

**Input:** Contextual rules evaluated against merged history (warehouse + same-day + current)

**History Sources (Merged):**
1. **Warehouse Historical** — Transactions before today 00:00 (30-day window default)
2. **Same-Day Transactions** — Transactions from 00:00 to investigation timestamp
3. **Current Transaction** — The transaction being investigated

**Key Characteristics:**
- ✅ Reflects customer's historical behavior
- ✅ Pattern-based assessment (cycling, recon breaks)
- ✅ More stable than transaction risk (less sensitive to outliers)
- ✅ Merged history includes same-day transactions (no data gaps)
- ✅ Automatic deduplication by hash
- ❌ Requires history window (needs data lookback)

**Output Example:**
```python
{
  "score": 35,
  "level": "Monitor",
  "triggered_rules": [
    {"code": "R-03", "name": "Multi-Tx Cycling", "score": 30},
  ],
  "history_context": {
    "transaction_count": 147,
    "cycling_count": 5,
    "recon_breaks": 2,
    "duplicate_po_count": 3,
    "off_hours_ratio": 0.18,
    "merged_sources": ["warehouse_history", "same_day", "current"]
  },
  "explanation": "Customer behaviour over 30 days (147 transactions). 1 pattern rule triggered."
}
```

**Calculation:**
```
Evaluate contextual rules against merged transaction history
Sum scores of triggered rules
Cap at 100
Return level based on threshold
```

### 3. Customer Risk

**Definition:** Score based on customer profile and investigation history.

**Input:** Customer KYC status, account characteristics, prior investigation history, and normalized behavioral metrics.

**Weighted Factors:**

| Factor | Weight | Meaning |
|--------|--------|---------|
| Alert Rate | 30% | Share of customer's transactions with prior alerts |
| Reconciliation Breaks | 25% | Historical frequency of recon breaks |
| Off-Hours Activity | 20% | Ratio of off-hours transactions |
| Cycling Patterns | 15% | Frequency of cycling events |
| Duplicate POs | 10% | Frequency of duplicate PO references |

**Key Characteristics:**
- ✅ Reflects customer's **intrinsic risk** (not transaction-specific)
- ✅ Uses saturating functions to avoid inflation with high activity
- ✅ Stable across different time periods
- ✅ Profile-based assessment (stable)
- ❌ Requires customer profile data

**Output Example:**
```python
{
  "score": 42,
  "level": "Monitor",
  "factors": [
    {"factor": "alert_rate", "weight": 0.30, "value": 0.40, "contribution": 12},
    {"factor": "recon_breaks", "weight": 0.25, "value": 0.25, "contribution": 6.25},
    {"factor": "off_hours", "weight": 0.20, "value": 0.35, "contribution": 7},
    {"factor": "cycling", "weight": 0.15, "value": 0.20, "contribution": 3},
    {"factor": "duplicate_po", "weight": 0.10, "value": 0.15, "contribution": 1.5}
  ],
  "explanation": "Customer profile based on 147 historical transactions. Risk factors within expected range."
}
```

**Calculation:**
```
For each factor: normalized_value × weight × 100
Sum contributions
Cap at 100
Return level based on threshold
```

### 4. Overall Investigation Risk

**Definition:** Weighted combination of the three independent risks.

**Formula:**
```
Overall Risk = (40% × Transaction Risk)
             + (35% × Behaviour Risk)
             + (25% × Customer Risk)
```

**Weights Rationale:**
- Transaction Risk (40%) — Immediate red flags matter most
- Behaviour Risk (35%) — Historical patterns are significant
- Customer Risk (25%) — Profile matters but less than transaction+history

**Output Example:**
```python
{
  "score": 40,
  "level": "Monitor",
  "breakdown": [
    {"type": "transaction", "score": 45, "level": "Monitor", "weight": 0.40, "contribution": 18},
    {"type": "behaviour", "score": 35, "level": "Monitor", "weight": 0.35, "contribution": 12.25},
    {"type": "customer", "score": 42, "level": "Monitor", "weight": 0.25, "contribution": 10.5}
  ],
  "explanation": "Overall risk combines: Transaction (45 × 0.40) + Behaviour (35 × 0.35) + Customer (42 × 0.25) = 40"
}
```

**Calculation:**
```
For each risk type: score × weight
Sum contributions
Round to nearest integer
Return level based on threshold
```

---

## Risk Scoring Examples

### Example 1: Clean Transaction

**Transaction:**
- Amount: $500 (within limits)
- Time: 10:00 AM (business hours)
- Pattern: routine
- Duplicate PO: No
- Oracle: approved

**Scores:**
```
Transaction Risk: 0 (no rules triggered) → Record Only
Behaviour Risk: 5 (clean history) → Record Only
Customer Risk: 12 (low-risk profile) → Record Only

Overall: (0 × 0.40) + (5 × 0.35) + (12 × 0.25) = 4
         → Record Only (no action)
```

### Example 2: Pattern Detected

**Transaction:**
- Amount: $1,100 (normal)
- Time: 15:30 (business hours)
- Pattern: **cycling** (3rd transaction in 4 hours)
- Duplicate PO: No
- Oracle: approved

**Scores:**
```
Transaction Risk: 30 (R-03 triggered) → Monitor
Behaviour Risk: 35 (cycling pattern in history) → Monitor
Customer Risk: 18 (standard profile) → Record Only

Overall: (30 × 0.40) + (35 × 0.35) + (18 × 0.25) = 24
         → Monitor (watch for patterns)
```

### Example 3: Suspicious Activity

**Transaction:**
- Amount: $5,000,000 (near full balance)
- Time: 23:30 (off-hours)
- Pattern: cycling
- Duplicate PO: Yes
- Oracle: **not in registry**

**Scores:**
```
Transaction Risk: 85 (R-01, R-02, R-03, R-05 triggered) → Immediate Investigation
Behaviour Risk: 55 (multiple patterns in history) → High Review
Customer Risk: 42 (mixed profile) → Monitor

Overall: (85 × 0.40) + (55 × 0.35) + (42 × 0.25) = 58
         → High Review (escalate for investigation)
```

---

## Implementation Details

### RuleEngine Class Methods

```python
class RuleEngine:
    # New: Calculate each risk type independently
    def calculate_transaction_risk(
        self,
        decoded: Dict,
        client: Dict
    ) -> Dict:
        """Score from base rules only"""
        
    def calculate_behaviour_risk(
        self,
        decoded: Dict,
        client: Dict,
        history_context: Dict
    ) -> Dict:
        """Score from contextual rules only"""
        
    def calculate_customer_risk(
        self,
        customer_id: str,
        history_metrics: Dict
    ) -> Dict:
        """Score from customer profile"""
        
    def calculate_overall_investigation_risk(
        self,
        transaction_risk: Dict,
        behaviour_risk: Dict,
        customer_risk: Dict,
        weights: Dict = None
    ) -> Dict:
        """Weighted combination (default: 40/35/25)"""
```

### Pipeline Integration

```python
# In backend/app/core/pipeline.py

# Step 1: Calculate transaction risk (immediate)
tx_risk = rule_engine.calculate_transaction_risk(decoded, client)

# Step 2: Decide if history check needed
if tx_risk["score"] >= HISTORY_THRESHOLD:
    merged_records = build_merged_transaction_history(...)
    history_context = build_history_context_from_records(merged_records, ...)
    behaviour_risk = rule_engine.calculate_behaviour_risk(decoded, client, history_context)
else:
    behaviour_risk = {"score": 0, "triggered_rules": []}

# Step 3: Calculate customer risk
customer_risk = rule_engine.calculate_customer_risk(client_id, history_context)

# Step 4: Calculate overall risk
overall_risk = rule_engine.calculate_overall_investigation_risk(
    transaction_risk, behaviour_risk, customer_risk
)

# Step 5: Persist all four scores
investigation_context = {
    "transaction_risk": tx_risk,
    "behaviour_risk": behaviour_risk,
    "customer_risk": customer_risk,
    "overall_investigation_risk": overall_risk
}
```

---

## Business Policy Configuration

### Adjustable Parameters

| Parameter | Default | Purpose |
|-----------|---------|---------|
| `HISTORY_THRESHOLD` | 25 | Score threshold above which history check is triggered |
| `CYCLING_PATTERN_MIN` | 3 | Minimum transactions in window to qualify as cycling |
| `RECON_BREAK_MIN` | 1 | Minimum prior recon breaks to trigger rule |
| `CUSTOMER_RISK_WEIGHTS` | 0.30/0.25/0.20/0.15/0.10 | Weights for customer risk factors |
| `OVERALL_RISK_WEIGHTS` | 0.40/0.35/0.25 | Weights for transaction/behaviour/customer |
| `HISTORY_DAYS` | 30 | Default lookback window (configurable per request) |

### Why Four Scores?

| Goal | How Four Scores Help |
|------|---------------------|
| **Transparency** | Clear breakdown of contributing factors |
| **Auditability** | Each risk type can be reviewed independently |
| **Compliance** | Support for different regulatory perspectives |
| **Debugging** | Identify where risk comes from (transaction vs. pattern vs. profile) |
| **Business Logic** | Different teams use different risk types for different decisions |

---

## Backward Compatibility

### Deprecated Method (Still Works)

```python
# Old approach (still supported for backward compatibility)
risk_score = rule_engine.calculate_risk(triggered_rules)

# New approach (recommended)
transaction_risk = rule_engine.calculate_transaction_risk(...)
behaviour_risk = rule_engine.calculate_behaviour_risk(...)
customer_risk = rule_engine.calculate_customer_risk(...)
overall_risk = rule_engine.calculate_overall_investigation_risk(...)
```

### Migration Path
1. Old code continues to work
2. New code uses new methods
3. Gradual transition to four-score model
4. Eventually deprecate old method

---

## Related Documentation

- [01-ARCHITECTURE.md](01-ARCHITECTURE.md) — System design and pipeline flow
- [03-DATA-MODEL.md](03-DATA-MODEL.md) — Data structures and evidence traceability
- [04-API-REFERENCE.md](04-API-REFERENCE.md) — API response schemas showing all four scores
- [SETUP.md](../SETUP.md) — Environment configuration for rule parameters

---

**Status:** ✅ Complete  
**Last Updated:** July 2026  
**Rules:** 8 deterministic rules implemented and tested
