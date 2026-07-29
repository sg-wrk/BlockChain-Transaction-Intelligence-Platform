# Documentation Index

## ✅ Current Documentation (Consolidated)

Use these documents. They contain all relevant information organized by topic.

### 1. [01-ARCHITECTURE.md](01-ARCHITECTURE.md)
**Complete system design and pipeline**

Covers:
- Core principles and design philosophy
- Delivery phases (1-8)
- Service architecture and mandatory service chain
- Core runtime flow (step-by-step investigation pipeline)
- Data contracts and investigation context
- Customer history merge strategy (HistoryBuilder)
- Guardrails, reliability, performance characteristics
- Future enhancements

**Replaces:** 00-execution-plan.md, original 01-hld.md, 02-lld.md, 12-architecture-onepager.md

### 2. [02-RULES-AND-RISK.md](02-RULES-AND-RISK.md)
**Rulebook and four-score risk model**

Covers:
- 8 deterministic rules (R-01 through R-08)
- Risk thresholds and false positive control
- Four independent risk scores:
  - Transaction Risk (base rules only)
  - Behaviour Risk (historical patterns)
  - Customer Risk (profile + history)
  - Overall Investigation Risk (weighted composite)
- Risk scoring examples and use cases
- Implementation details and pipeline integration
- Business policy configuration
- Backward compatibility

**Replaces:** 03-rulebook.md, 16-risk-engine-refactoring.md, 17-risk-engine-quick-reference.md

### 3. [03-DATA-MODEL.md](03-DATA-MODEL.md)
**Data structures, customer history, on-chain enhancements**

Covers:
- Core database tables (transactions, rules, clients, oracle_registry, narratives, audit_events)
- Traceability rule and evidence mapping
- Investigation context data contract
- Customer history merge strategy (3-source merge)
- HistoryBuilder service, engine, pipeline integration
- Audience-aware visibility and reporting
- On-chain data enhancements (Phases A–E)
- Performance characteristics

**Replaces:** 05-data-model.md, 14-customer-history-generation.md, 15-customer-history-quick-reference.md, 20-on-chain-enhancements-ps23.md

### 4. [04-API-REFERENCE.md](04-API-REFERENCE.md)
**Complete API documentation**

Covers:
- Base URL and authentication
- Audience values and role-based responses
- **Unified Investigation Endpoint** (Phase 10)
  - POST /api/investigations/{tx_hash}
  - Complete atomic response with all context
- Legacy endpoints (deprecated but supported)
- Error model and response codes
- Caching strategy and performance tips
- Rate limiting and pagination

**Replaces:** 04-api-contract.md, 19-api-additions-phase-10.md

### 5. [05-SETUP-AND-OPERATIONS.md](05-SETUP-AND-OPERATIONS.md)
**Environment configuration and operations**

Covers:
- Quick start (5 minutes)
- Prerequisites and installation steps
- All 12 environment variables (detailed reference)
- Configuration examples (development, staging, production)
- Loading environment variables
- Validation and health checks
- Complete troubleshooting guide

**Replaces:** 18-environment-reference.md, 06-beginner-runbook.md, 09-troubleshooting.md

---

## 📋 Special Purpose Docs (Kept As-Is)

These are not consolidated. They serve specific purposes for particular audiences.

### [07-demo-script.md](07-demo-script.md)
Live demo walkthrough for stakeholders and presentations.

### [08-testing-acceptance.md](08-testing-acceptance.md)
Acceptance test criteria and test case documentation.

### [DOCKER-COMMANDS.md](DOCKER-COMMANDS.md)
Complete reference for all Docker operations: starting/stopping services, health checks, loading data, viewing logs, executing commands in containers, rebuilding images, cleanup, troubleshooting, and monitoring. One-stop guide for all `docker compose` and `docker exec` commands.

### [10-judge-runbook.md](10-judge-runbook.md)
Runbook for judges/evaluators at hackathon.

### [11-five-minute-script.md](11-five-minute-script.md)
Quick pitch and 5-minute demonstration script.

### [13-handoff-checklist.md](13-handoff-checklist.md)
Checklist for handoff to operations or next team.

---

## 🗂️ Archived Documentation (Historical)

Kept for reference but **not actively maintained**. Extracted content has been merged into current docs.

### Legacy Phase Docs
- `00-execution-plan.md` → See 01-ARCHITECTURE.md (Phases section)
- `original-01-hld.md` → See 01-ARCHITECTURE.md (Service Architecture)
- `02-lld.md` → See 01-ARCHITECTURE.md (Backend Modules)
- `12-architecture-onepager.md` → See 01-ARCHITECTURE.md (Core Principles)

### Legacy Service Docs
- `03-rulebook.md` → See 02-RULES-AND-RISK.md
- `16-risk-engine-refactoring.md` → See 02-RULES-AND-RISK.md (Phase 8 deep dive)
- `17-risk-engine-quick-reference.md` → See 02-RULES-AND-RISK.md (visual guide)

### Legacy Data Docs
- `05-data-model.md` → See 03-DATA-MODEL.md
- `14-customer-history-generation.md` → See 03-DATA-MODEL.md (detailed)
- `15-customer-history-quick-reference.md` → See 03-DATA-MODEL.md (visual)
- `20-on-chain-enhancements-ps23.md` → See 03-DATA-MODEL.md (On-Chain section)

### Legacy API Docs
- `04-api-contract.md` → See 04-API-REFERENCE.md
- `19-api-additions-phase-10.md` → See 04-API-REFERENCE.md (Unified Endpoint)

### Legacy Setup Docs
- `06-beginner-runbook.md` → See 05-SETUP-AND-OPERATIONS.md (Quick Start)
- `09-troubleshooting.md` → See 05-SETUP-AND-OPERATIONS.md (Troubleshooting)
- `18-environment-reference.md` → See 05-SETUP-AND-OPERATIONS.md (Env Vars)

---

## 🎯 How to Use This Documentation

### For New Team Members
1. Start with [README.md](../README.md) for overview
2. Read [01-ARCHITECTURE.md](01-ARCHITECTURE.md) for system design
3. Skim [02-RULES-AND-RISK.md](02-RULES-AND-RISK.md) for rules
4. Review [05-SETUP-AND-OPERATIONS.md](05-SETUP-AND-OPERATIONS.md) to set up locally
5. Refer to [04-API-REFERENCE.md](04-API-REFERENCE.md) when calling APIs

### For Developers
- **Architecture questions** → [01-ARCHITECTURE.md](01-ARCHITECTURE.md)
- **API implementation** → [04-API-REFERENCE.md](04-API-REFERENCE.md)
- **Data model questions** → [03-DATA-MODEL.md](03-DATA-MODEL.md)
- **Rule engine details** → [02-RULES-AND-RISK.md](02-RULES-AND-RISK.md)
- **Environment setup** → [05-SETUP-AND-OPERATIONS.md](05-SETUP-AND-OPERATIONS.md)

### For Operations/DevOps
- **Setup instructions** → [05-SETUP-AND-OPERATIONS.md](05-SETUP-AND-OPERATIONS.md) (Quick Start + Env Vars)
- **Troubleshooting** → [05-SETUP-AND-OPERATIONS.md](05-SETUP-AND-OPERATIONS.md) (Troubleshooting section)
- **Health checks** → [05-SETUP-AND-OPERATIONS.md](05-SETUP-AND-OPERATIONS.md) (Validation section)

### For Compliance/Audit
- **Risk model** → [02-RULES-AND-RISK.md](02-RULES-AND-RISK.md)
- **Data traceability** → [03-DATA-MODEL.md](03-DATA-MODEL.md) (Traceability Rule)
- **Audit trail** → [03-DATA-MODEL.md](03-DATA-MODEL.md) (Database tables)

### For Product/Demo
- **Demo script** → [07-demo-script.md](07-demo-script.md)
- **5-minute pitch** → [11-five-minute-script.md](11-five-minute-script.md)
- **Acceptance criteria** → [08-testing-acceptance.md](08-testing-acceptance.md)

---

## 📊 File Statistics

| Category | Count | Total Lines | Status |
|----------|-------|-------------|--------|
| **Active Docs** | 5 | ~2,500 | ✅ Current & maintained |
| **Special Purpose** | 5 | ~300 | ✅ Kept as-is |
| **Archived (Historical)** | 16 | ~1,500 | 📦 For reference only |
| **Total** | 26 | ~4,300 | — |

---

## 📝 Documentation Standards

### New docs should:
1. **Be consolidated by topic** — One comprehensive doc per service/component
2. **Remove redundancy** — No duplicate content across docs
3. **Include concrete examples** — Code samples, diagrams, tables
4. **Be searchable** — Clear section headers, table of contents
5. **Have related links** — Cross-reference other docs at bottom

### Structure template:
```markdown
# Topic Title

## Overview / Problem Statement

## Solution Architecture

## Implementation Details

## Examples / Use Cases

## Performance / Reliability

## Related Documentation

**Status:** ✅ Complete  
**Last Updated:** Month Year
```

---

**Documentation Consolidation Status:** ✅ Complete (July 2026)  
**Next Review:** Q4 2026
