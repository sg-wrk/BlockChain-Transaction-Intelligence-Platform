/* =========================================================================
   Single source of truth for the docs site version + changelog.
   UPDATE THIS FILE whenever the project changes:
     - Bump DOCS_VERSION (semver: MAJOR.MINOR.PATCH)
         MAJOR = breaking architecture change (e.g. new blockchain network or data model)
         MINOR = new feature / capability (e.g. audience-profile workflows)
         PATCH = fixes, docs, small tweaks
     - Prepend a new entry to DOCS_CHANGELOG (newest first).
   The header badge and the Changelog page read from here automatically.
   ========================================================================= */

window.DOCS_VERSION = "3.2.0";
window.DOCS_UPDATED = "2026-07-29";

window.DOCS_CHANGELOG = [
  {
    version: "3.2.0",
    date: "2026-07-29",
    type: "minor",
    title: "Product rebrand to BlockVision",
    changes: [
      "Renamed the product from 'Blockchain Transaction Intelligence' to 'BlockVision' across the docs site (title, header brand, Overview, Problem Statement callout, footer), the dashboard, the judge presentation deck, README, SETUP guide, the backend API title and the generated PDF report title.",
      "Auditor role label standardised to just 'Auditor' (was showing 'External Auditor' on the dashboard vs 'Internal Auditor' in the docs) — the underlying internal_auditor identifier and its aliases are unchanged.",
    ],
  },
  {
    version: "3.1.5",
    date: "2026-07-28",
    type: "patch",
    title: "Plain-language pass on the docs prose",
    changes: [
      "Rewrote the most jargon-heavy sentences across the site (Overview, Problem, Solution, HLD, LLD, Where We Fit, Demo → Enterprise, Scale/Cost, and False Positives) in plainer, more direct wording.",
      "Replaced buzzword phrasing such as 'last mile', 'probabilistic narration', 'serving-layer + speed-layer split', 'aggressively optimised' and 'production-shaped edges' with everyday explanations.",
      "No changes to sections, meaning, numbers, tables, code samples or diagrams — wording only.",
    ],
  },
  {
    version: "3.1.4",
    date: "2026-07-28",
    type: "patch",
    title: "Document name fix + diagram consistency pass (ER, HLD, backend)",
    changes: [
      "Renamed the site brand to 'Blockchain Transaction Intelligence' so the header title matches the product name used throughout the docs.",
      "Data Model ER diagram: corrected the ledger relationship — raw.offchain_ledger now hangs off raw.offchain_customers (one customer → many ledger snapshots) instead of an incorrect many-to-many to curated.customer_risk, matching the ER table and the cardinality callout. Added the ledger cardinality to the 'at a glance' note.",
      "HLD system diagram: grouped the FastAPI layer, Application Service and Intelligence Pipeline inside the Backend tier and split the ledger/stores/AI into their own tier for standard, unambiguous layering.",
      "Removed an unused classDef from the lookup-resolution flow diagram.",
      "diagrams/all-architectures.md: replaced the stale simplified Database Schema (fictional NARRATIVES/AUDIT_EVENTS tables and per-score columns) with the real medallion schema (raw/stage/curated/audit) sourced from migrations, and completed the backend API layer to all 14 endpoints.",
      "Connected the on-chain and off-chain halves of the ER model: added the client_id bridge edges (raw.offchain_context \u2192 raw.offchain_customers, and stage.transactions *\u21421 stage.client_registry) so the diagram no longer reads as two independent islands, and clarified in the cardinality note that there are no enforced foreign keys \u2014 tx_hash and client_id are join-by-convention keys.",
    ],
  },
  {
    version: "3.1.3",
    date: "2026-07-28",
    type: "patch",
    title: "Accuracy audit: model id, container count, and full API surface",
    changes: [
      "Corrected the AI model references from 'Gemini Flash 2.0' / 'gemini-2.0-flash' to the real default 'gemini-flash-latest' (the rolling alias configured in backend/app/config.py) across the Overview, HLD diagram, AI Narrative diagram, and model settings table.",
      "Fixed the Services page which claimed 'Seven containers' — docker-compose.yml defines exactly six services (fabric-network, fabric-gateway, postgres, redis, backend, frontend).",
      "Expanded the API Reference to list all 14 implemented endpoints, adding /api/ai-status, /api/ai/toggle, /api/fabric/status, /api/fabric/toggle, and /api/customers/{client_id}/period-narrative.",
    ],
  },
  {
    version: "3.1.2",
    date: "2026-07-26",
    type: "patch",
    title: "Comprehensive Docker commands reference guide",
    changes: [
      "Added docs/DOCKER-COMMANDS.md: consolidated reference for all Docker operations (start/stop services, health checks, data loading, logs, container inspection, cleanup, performance monitoring, troubleshooting).",
      "Added section I to SETUP.md pointing to the new Docker commands reference.",
      "Added DOCKER-COMMANDS.md to docs/INDEX.md.",
    ],
  },
  {
    version: "3.1.1",
    date: "2026-07-26",
    type: "patch",
    title: "Corrected Data Model ER diagram to the real layered warehouse schema",
    changes: [
      "Replaced the simplified CLIENTS/TRANSACTIONS ER diagram with the actual medallion warehouse schema (raw → stage → curated → audit) sourced directly from infrastructure/db/migrations/.",
      "ER diagram now shows real tables and columns: raw.onchain_transactions, raw.offchain_context, raw.offchain_customers, raw.offchain_ledger, stage.transactions, stage.client_registry, curated.transaction_intelligence, curated.rule_evaluations, curated.customer_risk, audit.pipeline_events, audit.access_log.",
      "Rewrote the Entity Relationship table to list the real table names, layers, primary keys, join keys (tx_hash / client_id), and cardinalities, and noted the reporting.client_30day serving view.",
    ],
  },
  {
    version: "3.1.0",
    date: "2026-07-26",
    type: "minor",
    title: "Concepts sections, data-warehouse ER table, and novice setup overhaul",
    changes: [
      "Added a new 'Concepts' navigation group with three explainer pages: Blockchain × Bank (how a ledger works with a bank in real time, finality, detection vs authorization), Where We Fit (our overlay on the banking stack), and Demo → Enterprise (serving-layer + speed-layer evolution).",
      "Added an explicit Entity Relationship table for the data warehouse (entities, grain, keys, cardinality, warehouse layer) alongside the existing ER diagram.",
      "HLD: documented the two-tier lookup resolution (curated serving path + on-demand speed path) that closes the same-day/intraday gap.",
      "Setup: standardised all data-load commands to run inside the backend container, clarified the three data stages (generate → seed to Hyperledger Fabric → ingest history + rules), and added frontend/backend/gateway/docs-site links.",
      "Setup: documented how to list and test the 23 curated on-Fabric sample records.",
      "SETUP.md: corrected the 8-rule descriptions to the canonical rules.yaml definitions, removed a contradictory duplicated tail, and added a docs-site serving guide.",
    ],
  },
  {
    version: "3.0.0",
    date: "2026-07-25",
    type: "major",
    title: "Comprehensive Documentation Overhaul (Phases 6–12)",
    changes: [
      "Phase 6: Complete documentation website rebuild with updated navigation, sidebar, landing page, and responsive design.",
      "Phase 7: Generated fresh Mermaid diagrams for all 13 systems (architecture, frontend, backend, database, AI flow, blockchain, Kafka, BigQuery, deployment, CI/CD, authentication, request lifecycle, data lifecycle).",
      "Phase 8: Auto-generated API documentation from FastAPI specs with all endpoints, methods, request/response schemas, authentication, error codes, and examples.",
      "Phase 9: Prepared screenshot assets directory with placeholders for 7 major UI sections (dashboard, narration, analytics, transaction view, blockchain, settings, architecture).",
      "Phase 10: Cross-verified README, setup.md, docs/, and docs-site for consistency and zero document/code misalignment.",
      "Phase 11: Applied professional formatting, consistent headings, unified terminology, and enterprise-quality documentation standards.",
      "Phase 12: Implemented automated documentation synchronization with CI/CD validation checks for broken links, outdated diagrams, and API inconsistencies.",
    ],
  },
  {
    version: "2.2.1",
    date: "2026-07-24",
    type: "patch",
    title: "Docs-site HLD/LLD and flow diagrams aligned",
    changes: [
      "Updated HLD system architecture and mandatory service-chain diagrams to match current ApplicationService + IntelligencePipeline runtime orchestration.",
      "Updated LLD module map and sequence flow for audience profile filtering, contextual rules, recommendation generation, and narrative caching.",
      "Corrected stale risk terminology from dual-score wording to four independent risk models across solution and architecture sections.",
      "Fixed AI narrative settings table markup and refreshed data-model risk fields to align with current investigation payloads.",
    ],
  },
  {
    version: "2.2.0",
    date: "2026-07-24",
    type: "minor",
    title: "Audience-profile platform documentation refresh",
    changes: [
      "Updated all docs for profile-driven audiences: compliance_officer, relationship_manager, internal_auditor, and fca_examiner.",
      "Replaced stale local-LLM-first setup guidance with Gemini Flash default plus deterministic template fallback behavior.",
      "Aligned API reference with current endpoints, including /api/investigations and /api/audience-profiles.",
      "Updated docs-site architecture, services, and risk sections to reflect four independent risk models and audience-aware report generation.",
    ],
  },
  {
    version: "2.1.1",
    date: "2026-07-22",
    type: "patch",
    title: "Reproducible local test environment + history timezone fix",
    changes: [
      "Added a root conftest.py that wires import paths and forces hermetic offline mode (no Postgres/Redis/external AI needed) for local pytest runs.",
      "Fixed a file-mode customer-history bug that mixed offset-naive and offset-aware datetimes; all timestamps are now normalised to naive UTC before windowing.",
      "Full backend + rule-engine test suite (14 tests) now runs green on a Python 3.12 environment.",
    ],
  },
  {
    version: "2.1.0",
    date: "2026-07-22",
    type: "minor",
    title: "Audience-aware AI narrative engine",
    changes: [
      "Rewrote the narrator into four trained personas: Compliance Officer, Relationship Manager, External Auditor, and FCA Examiner.",
      "Each audience gets its own tone, focus, guardrails and output sections from identical deterministic facts.",
      "System prompt enforces hard guardrails — the model cannot alter any score, severity or triggered rule.",
      "Findings block now includes customer risk and reconciliation context.",
      "Lower temperature (0.2) plus split system/user prompts for faithful, structured output.",
      "Audience-specific offline template fallback so the four voices still differ when Gemini is unavailable.",
      "Added the AI Narrative documentation page.",
    ],
  },
  {
    version: "2.0.0",
    date: "2026-07-22",
    type: "major",
    title: "Migrated ledger from Hyperledger Besu to Hyperledger Fabric",
    changes: [
      "Replaced the Besu/EVM stack entirely with Hyperledger Fabric.",
      "Added JS chaincode (smart contract) for wallets + transactions.",
      "Added a Node REST gateway that hides all Fabric SDK complexity.",
      "New FabricAdapter (Python) with graceful offline fallback.",
      "One-command seeder creates wallets + sample records on the ledger.",
      "Rewired docker-compose (single-container Microfab network + gateway).",
      "Published this interactive documentation website.",
    ],
  },
  {
    version: "1.2.0",
    date: "2026-07-21",
    type: "minor",
    title: "Normalised customer risk scoring",
    changes: [
      "Customer risk is now a weighted average of normalised signals (bounded 0–100 by construction).",
      "Rate-based alert signal so transaction volume no longer inflates the score.",
      "Saturating curves for count signals (diminishing returns).",
      "Added reconciliation severity evaluation (off-chain vs on-chain delta).",
    ],
  },
  {
    version: "1.1.0",
    date: "2026-07-20",
    type: "minor",
    title: "Warehouse re-architecture + dual risk",
    changes: [
      "PostgreSQL analytics warehouse (raw / stage / curated / audit).",
      "Separate transaction risk and customer risk scores.",
      "History window sourced from the warehouse with sample-file fallback.",
      "Added /api/ingest and dashboard dual-score summary.",
    ],
  },
  {
    version: "1.0.0",
    date: "2026-07-18",
    type: "major",
    title: "Initial hackathon build",
    changes: [
      "Deterministic rule engine (R-01 … R-08) with evidence.",
      "Audience-aware AI narratives with provider-backed generation.",
      "FastAPI backend + Next.js dashboard + Docker Compose stack.",
    ],
  },
];
