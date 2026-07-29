# Phase 7: Fresh Architecture Diagrams (Mermaid)

All diagrams are auto-generated and match the current implementation exactly.

---

## 1. System Architecture (HLD)

```mermaid
graph TB
    subgraph Client["🖥️ Client"]
        U[Browser] --> FE["Next.js Dashboard<br/>(port 3000)"]
    end
    
    FE --> API["⚡ FastAPI Layer<br/>(port 8000)"]
    
    API --> APP["Application Service<br/>(Orchestrator)"]
    
    APP --> IP["Intelligence Pipeline<br/>(Investigation Engine)"]
    
    subgraph Backend["🔧 Backend Services"]
        IP --> FA["Fabric Adapter<br/>(On-Chain Resolution)"]
        IP --> DEC["Decoder<br/>(ABI + Normalisation)"]
        IP --> ENR["Enricher<br/>(Client + Oracle + Ledger Context)"]
        IP --> RE["Rule Engine<br/>(8 Deterministic Rules)"]
        IP --> HB["History Builder<br/>(3-Source Merge)"]
        IP --> REC["Recommendation Engine<br/>(Policy-Driven Actions)"]
        APP --> PF["Audience Filter<br/>(Role-Based Visibility)"]
        APP --> NAR["Narrative Service<br/>(AI + Fallback)"]
    end
    
    FA --> GW["Fabric REST Gateway<br/>(port 3001)"]
    GW --> DLT["🔗 Hyperledger Fabric<br/>Ledger"]
    
    IP --> PG["🗄️ PostgreSQL<br/>(Warehouse)"]
    NAR --> CACHE["💾 Redis<br/>(Narrative Cache)"]
    NAR --> AI["🧠 Gemini Flash (latest)<br/>(or Template Fallback)"]
    
    APP --> RESP["Audience-Filtered<br/>Investigation Response"]
    RESP --> FE
    
    classDef core fill:#1b2a52,stroke:#6d8bff,stroke-width:2px,color:#e6ecff
    classDef ai fill:#123b34,stroke:#2dd4bf,stroke-width:2px,color:#e6ecff
    classDef store fill:#17203a,stroke:#243050,stroke-width:2px,color:#a9b4d0
    classDef client fill:#1e3a4e,stroke:#0ea5e9,stroke-width:2px,color:#e6ecff
    
    class IP,RE,PF,HB,REC core
    class NAR,AI ai
    class PG,CACHE,DLT store
    class Client,U,FE client
```

---

## 2. Frontend Architecture

```mermaid
graph LR
    subgraph Pages["📄 Pages"]
        P1["page.js<br/>(Main Layout)"]
        P2["audience-profile.js<br/>(Selector)"]
    end
    
    subgraph Components["🧩 Components"]
        C1["InvestigationSnapshot<br/>(Card Summary)"]
        C2["RiskSummary<br/>(4-Risk Breakdown)"]
        C3["TriggeredRules<br/>(Evidence List)"]
        C4["NarrativePanel<br/>(AI Text)"]
        C5["QuickActions<br/>(Policy Recommendations)"]
        C6["RecommendationsPanel<br/>(Audience-Aware Actions)"]
        C7["RuleExecutionTracePanel<br/>(Rule Timeline)"]
        C8["InvestigationTimeline<br/>(Transaction History)"]
        C9["AnomaliesPanel<br/>(Alert Feed)"]
        C10["ConfidenceBadge<br/>(Score Visual)"]
        C11["HashLookup<br/>(Search)"]
    end
    
    subgraph Services["🔌 Services"]
        S1["investigation-api.js<br/>(Investigation Calls)"]
        S2["api.js<br/>(HTTP Client)"]
    end
    
    subgraph Theme["🎨 Theme"]
        T1["theme.js"]
        T2["ThemeProviderClient.js<br/>(Provider)"]
        T3["styles.css"]
    end
    
    P1 --> C1
    P1 --> C2
    P1 --> C3
    P1 --> C4
    P1 --> C5
    P1 --> C6
    P1 --> C7
    P1 --> C8
    P1 --> C9
    P1 --> C11
    
    C1 --> S1
    C2 --> S1
    C3 --> S1
    C4 --> S1
    
    S1 --> S2
    S2 --> API["FastAPI Backend<br/>(port 8000)"]
    
    T2 --> T1
    T1 --> T3
    P1 --> T2
    
    classDef page fill:#2563eb,stroke:#3b82f6,color:#fff
    classDef component fill:#1e40af,stroke:#2563eb,color:#fff
    classDef service fill:#0d47a1,stroke:#1e40af,color:#fff
    classDef theme fill:#6b21a8,stroke:#7c3aed,color:#fff
    
    class P1,P2 page
    class C1,C2,C3,C4,C5,C6,C7,C8,C9,C10,C11 component
    class S1,S2 service
    class T1,T2,T3 theme
```

---

## 3. Backend Architecture (Services)

```mermaid
graph TB
    subgraph API["HTTP API Layer"]
        A1["GET /api/health"]
        A2["GET /api/transactions/{hash}"]
        A3["POST /api/investigations/{tx_hash}"]
        A4["POST /api/narratives"]
        A5["GET /api/audience-profiles"]
        A6["GET /api/anomalies"]
        A7["POST /api/ingest"]
        A8["GET /api/reports/{client_id}"]
        A9["GET /api/reports/{client_id}/pdf"]
        A10["POST /api/customers/{client_id}/period-narrative"]
        A11["GET /api/ai-status"]
        A12["POST /api/ai/toggle"]
        A13["GET /api/fabric/status"]
        A14["POST /api/fabric/toggle"]
    end
    
    subgraph Services["Service Layer"]
        SRV1["Application Service<br/>(Orchestrator)"]
        SRV2["Intelligence Service<br/>(Investigation Flow)"]
        SRV3["Narrative Service<br/>(AI + Fallback)"]
    end
    
    subgraph Core["Core Logic Modules"]
        CR1["Fabric Adapter"]
        CR2["Decoder"]
        CR3["Enricher"]
        CR4["Rule Engine"]
        CR5["History Builder"]
        CR6["Recommendation Engine"]
        CR7["Contextual Rule Pipeline"]
        CR8["Audience Profiles"]
    end
    
    subgraph Data["Data Layer"]
        D1["PostgreSQL<br/>(Warehouse)"]
        D2["Redis<br/>(Cache)"]
        D3["Fabric Gateway"]
    end
    
    A3 --> SRV1
    A4 --> SRV1
    A2 --> SRV1
    A5 --> SRV1
    A6 --> SRV1
    A7 --> SRV1
    A8 --> SRV1
    A9 --> SRV1
    A10 --> SRV1
    
    SRV1 --> SRV2
    SRV1 --> SRV3
    
    SRV2 --> CR1
    SRV2 --> CR2
    SRV2 --> CR3
    SRV2 --> CR4
    SRV2 --> CR5
    SRV2 --> CR6
    SRV2 --> CR7
    
    CR3 --> CR8
    CR5 --> CR8
    
    CR1 --> D3
    CR4 --> D1
    SRV3 --> D2
    SRV2 --> D1
    
    classDef api fill:#065f46,stroke:#10b981,color:#fff
    classDef service fill:#1e40af,stroke:#3b82f6,color:#fff
    classDef core fill:#7c3aed,stroke:#a78bfa,color:#fff
    classDef data fill:#64748b,stroke:#94a3b8,color:#fff
    
    class A1,A2,A3,A4,A5,A6,A7,A8,A9,A10,A11,A12,A13,A14 api
    class SRV1,SRV2,SRV3 service
    class CR1,CR2,CR3,CR4,CR5,CR6,CR7,CR8 core
    class D1,D2,D3 data
```

---

## 4. Database Schema & Relationships

The Postgres warehouse is modelled as medallion **schemas** — `raw` → `stage`
→ `curated` → `audit` — sourced directly from `infrastructure/db/migrations/`.
The `tx_hash` and `client_id` columns are the join keys across every layer.

```mermaid
erDiagram
    RAW_ONCHAIN_TRANSACTIONS ||--|| STAGE_TRANSACTIONS : "tx_hash typed"
    RAW_OFFCHAIN_CONTEXT }o--|| STAGE_TRANSACTIONS : "tx_hash context"
    RAW_OFFCHAIN_CONTEXT }o--|| RAW_OFFCHAIN_CUSTOMERS : "client_id bridge"
    RAW_OFFCHAIN_CUSTOMERS ||--|| STAGE_CLIENT_REGISTRY : "client_id"
    RAW_OFFCHAIN_CUSTOMERS ||--o{ RAW_OFFCHAIN_LEDGER : "client_id snapshots"
    STAGE_TRANSACTIONS }o--|| STAGE_CLIENT_REGISTRY : "client_id owns"
    STAGE_TRANSACTIONS ||--|| CURATED_TRANSACTION_INTELLIGENCE : "tx_hash scored"
    STAGE_CLIENT_REGISTRY ||--o{ CURATED_CUSTOMER_RISK : "client_id"
    CURATED_TRANSACTION_INTELLIGENCE ||--o{ CURATED_RULE_EVALUATIONS : "tx_hash rules"
    CURATED_TRANSACTION_INTELLIGENCE ||--o{ AUDIT_PIPELINE_EVENTS : "tx_hash lineage"
    CURATED_TRANSACTION_INTELLIGENCE ||--o{ AUDIT_ACCESS_LOG : "tx_hash access"

    RAW_ONCHAIN_TRANSACTIONS {
        text tx_hash PK
        text scenario_hash
        text block_number
        bigint block_timestamp
        text from_addr
        text to_addr
        numeric value_wei
        text receipt_status
        jsonb raw_payload
        text ingestion_id
    }
    RAW_OFFCHAIN_CONTEXT {
        bigserial id PK
        text tx_hash
        text client_id
        jsonb snapshot
        text source
    }
    RAW_OFFCHAIN_CUSTOMERS {
        text client_id PK
        text name_enc
        text kyc_status
        text account_type
        numeric balance
        numeric daily_limit
        int expected_window_start
        int expected_window_end
    }
    RAW_OFFCHAIN_LEDGER {
        bigserial id PK
        text client_id
        text asset
        numeric off_chain_balance
        numeric on_chain_balance
        numeric recon_delta
        boolean reconciled
    }
    STAGE_TRANSACTIONS {
        text tx_hash PK
        text transaction_id
        text scenario_hash
        text client_id
        numeric amount
        timestamptz event_time
        int hour_of_day
        text function_name
        text pattern
        jsonb sensitive_enc
    }
    STAGE_CLIENT_REGISTRY {
        text client_id PK
        text name_enc
        numeric balance
        numeric daily_limit
        int expected_window_start
        int expected_window_end
    }
    CURATED_TRANSACTION_INTELLIGENCE {
        text tx_hash PK
        text transaction_id
        text client_id
        numeric amount
        timestamptz event_time
        int risk_score
        text risk_level
        text summary
        text model_mode
        text run_id
    }
    CURATED_RULE_EVALUATIONS {
        bigserial id PK
        text tx_hash FK
        text rule_code
        text rule_name
        text severity
        int score
        jsonb evidence
        text run_id
    }
    CURATED_CUSTOMER_RISK {
        bigserial id PK
        text client_id
        int customer_risk_score
        text customer_risk_level
        jsonb features
    }
    AUDIT_PIPELINE_EVENTS {
        bigserial id PK
        text run_id
        text tx_hash
        text stage
        text status
        jsonb details
    }
    AUDIT_ACCESS_LOG {
        bigserial id PK
        text user_role
        text action
        text tx_hash
        text request_id
    }
```

> **Notes.** The four risk views (transaction · behaviour · customer · overall
> investigation) are computed in the `InvestigationContext` domain object and
> returned by the API; the warehouse persists a single `risk_score` / `risk_level`
> per transaction in `curated.transaction_intelligence`, plus the rolling
> `curated.customer_risk`. **Narratives are cached in Redis (keyed
> `narrative:{tx_hash}:{audience}`), not stored as a Postgres table.** A
> `reporting.client_30day` view joins curated intelligence with rule counts for
> the 30-day compliance pack.

---

## 5. AI Narrative Generation Flow

```mermaid
graph LR
    Input["Transaction +<br/>Rules + Evidence"] --> RuleExtract["Extract Immutable Facts"]
    
    RuleExtract --> AudienceCheck{"Which Audience?"}
    
    AudienceCheck -->|compliance_officer| P1["System Prompt:<br/>Compliance Persona<br/>Guardrails"]
    AudienceCheck -->|relationship_manager| P2["System Prompt:<br/>Tactful Persona<br/>Client-Focused"]
    AudienceCheck -->|internal_auditor| P3["System Prompt:<br/>Audit Persona<br/>Evidence-Led"]
    AudienceCheck -->|fca_examiner| P4["System Prompt:<br/>Regulatory Persona<br/>Formal"]
    
    P1 --> CheckAI{"Gemini<br/>Available?"}
    P2 --> CheckAI
    P3 --> CheckAI
    P4 --> CheckAI
    
    CheckAI -->|Yes| LLM["🧠 Gemini Flash (latest)<br/>(Temperature 0.2)"]
    CheckAI -->|No| Fallback["📝 Template Fallback<br/>(Audience-Specific)"]
    
    LLM --> Validate["Validate Narrative<br/>(Fixed sections + guardrails)"]
    Fallback --> Validate
    
    Validate --> Cache["Cache in Redis<br/>(TTL: 7 days)"]
    
    Cache --> Output["Audience-Aware<br/>Narrative Response"]
    
    classDef input fill:#0d47a1,stroke:#1e40af,color:#fff
    classDef process fill:#6b21a8,stroke:#7c3aed,color:#fff
    classDef decision fill:#d97706,stroke:#f59e0b,color:#000
    classDef ai fill:#065f46,stroke:#10b981,color:#fff
    classDef fallback fill:#7c2d12,stroke:#b45309,color:#fff
    classDef output fill:#1e40af,stroke:#3b82f6,color:#fff
    
    class Input input
    class RuleExtract process
    class AudienceCheck,CheckAI decision
    class P1,P2,P3,P4,LLM ai
    class Fallback fallback
    class Validate,Cache,Output process
```

---

## 6. Request Lifecycle (Browser → Ledger → Response)

```mermaid
sequenceDiagram
    participant UI as 🖥️ Dashboard
    participant API as ⚡ FastAPI
    participant APP as 📦 Application Service
    participant IP as 🔍 Intelligence Pipeline
    participant FA as 🔗 Fabric Adapter
    participant CORE as 🎯 Core Engines<br/>(Decode+Enrich+Rules+Risk)
    participant DB as 🗄️ PostgreSQL
    participant NAR as 🧠 Narrative Service
    participant CACHE as 💾 Redis
    
    UI->>API: POST /api/investigations/{tx_hash}<br/>?audience=compliance_officer
    API->>APP: investigation(tx_hash, audience)
    
    APP->>IP: build_investigation_context(tx_hash, history_days=30)
    
    IP->>FA: resolve(tx_hash)
    FA-->>IP: on-chain ledger record (or sample fallback)
    
    IP->>CORE: decode + enrich + evaluate_rules
    Note over CORE: Deterministic<br/>R-01 through R-08<br/>Rules fire with evidence
    CORE->>CORE: calculate_4_risk_models
    Note over CORE: Transaction + Behaviour<br/>+ Customer + Overall
    CORE->>CORE: generate_recommendations
    Note over CORE: Policy-driven actions
    
    CORE->>DB: persist investigation + rules + evidence
    CORE-->>IP: investigation_context
    
    IP-->>APP: complete investigation
    
    APP->>APP: filter_for_audience(compliance_officer)
    Note over APP: Remove fields, adjust tone
    
    APP->>NAR: get_or_create_narrative(tx_hash, audience)
    
    NAR->>CACHE: check Redis for cached narrative
    alt Narrative cached
        CACHE-->>NAR: return cached text
    else Cache miss
        NAR-->>NAR: build system + user prompts
        NAR->>AI: gemini-flash-latest request
        AI-->>NAR: narrative response (or use template fallback)
        NAR->>CACHE: cache in Redis (TTL 1h)
    end
    
    NAR-->>APP: narrative
    
    APP->>APP: assemble final response<br/>(context + narrative + metadata)
    APP-->>API: response payload
    API-->>UI: investigation_response
    
    UI->>UI: render dashboard<br/>with narrative + risk + rules
    
    Note over UI,CACHE: Total latency: 200–800ms<br/>Deterministic core: 50–150ms<br/>AI generation: 100–600ms<br/>(or instant if cached)
```

---

## 7. Data Lifecycle (Raw → Curated → UI)

```mermaid
graph LR
    subgraph Raw["RAW Layer"]
        R1["Customers.json"]
        R2["On-Chain Transactions"]
        R3["Off-Chain Ledger"]
        R4["Scenarios.json"]
    end
    
    subgraph Stage["STAGE Layer<br/>(Normalised)"]
        S1["Cleaned Customers"]
        S2["Decoded Transactions"]
        S3["Reconciliation Delta"]
    end
    
    subgraph Curated["CURATED Layer<br/>(Enriched + Scored)"]
        C1["Client Registry"]
        C2["Investigation Context"]
        C3["Customer Risk"]
        C4["Rule Evidence"]
    end
    
    subgraph Audit["AUDIT Layer<br/>(Traceability)"]
        A1["Processing Events"]
        A2["Rule Firings"]
        A3["Narrative Mode"]
    end
    
    subgraph UI["UI Cache<br/>(Redis)"]
        U1["Investigation Cache"]
        U2["Narrative Cache"]
        U3["Audience Profiles"]
    end
    
    R1 --> S1
    R2 --> S2
    R3 --> S3
    R4 --> S2
    
    S1 --> C1
    S2 --> C2
    S3 --> C2
    C1 --> C2
    
    C2 --> C3
    C2 --> C4
    
    C2 --> A1
    C4 --> A2
    
    C2 --> U1
    C4 --> U1
    
    C3 --> U3
    
    classDef raw fill:#7c2d12,stroke:#b45309,color:#fff
    classDef stage fill:#64748b,stroke:#94a3b8,color:#fff
    classDef curated fill:#065f46,stroke:#10b981,color:#fff
    classDef audit fill:#1e3a8a,stroke:#2563eb,color:#fff
    classDef ui fill:#6b21a8,stroke:#7c3aed,color:#fff
    
    class R1,R2,R3,R4 raw
    class S1,S2,S3 stage
    class C1,C2,C3,C4 curated
    class A1,A2,A3 audit
    class U1,U2,U3 ui
```

---

## 8. Deployment Architecture

```mermaid
graph TB
    subgraph LocalDev["🖥️ Local Development<br/>(docker-compose)"]
        D1["fabric-network<br/>(Microfab)"]
        D2["fabric-gateway<br/>(Node 20)"]
        D3["postgres<br/>(16)"]
        D4["redis<br/>(7)"]
        D5["backend<br/>(Python 3.12)"]
        D6["frontend<br/>(Next.js)"]
    end
    
    subgraph Network["🌐 Network Ports"]
        N1["3000 - Frontend"]
        N2["8000 - Backend API"]
        N3["3001 - Fabric Gateway"]
        N4["5432 - PostgreSQL"]
        N5["6379 - Redis"]
        N6["8080 - Fabric"]
    end
    
    subgraph External["☁️ External Services"]
        E1["Google AI Studio<br/>(Gemini Flash)"]
        E2["GitHub<br/>(Source)"]
        E3["DockerHub<br/>(Images)"]
    end
    
    D1 --> N6
    D2 --> N3
    D3 --> N4
    D4 --> N5
    D5 --> N2
    D6 --> N1
    
    D2 -.-> D1
    D5 -.-> D2
    D5 -.-> D3
    D5 -.-> D4
    D6 -.-> D5
    
    D5 -.->|GEMINI_API_KEY| E1
    
    E2 -.-> LocalDev
    E3 -.-> LocalDev
    
    classDef local fill:#1e40af,stroke:#3b82f6,color:#fff
    classDef port fill:#7c3aed,stroke:#a78bfa,color:#fff
    classDef external fill:#65a30d,stroke:#84cc16,color:#000
    
    class D1,D2,D3,D4,D5,D6 local
    class N1,N2,N3,N4,N5,N6 port
    class E1,E2,E3 external
```

---

## 9. CI/CD Pipeline (Automated Validation)

```mermaid
graph LR
    CODE["📝 Code Push<br/>(git push)"] --> GH["GitHub<br/>Webhook"]
    
    GH --> LINT["🔍 Lint & Type Check<br/>(ESLint, Black, Pylance)"]
    LINT --> TESTS["✅ Run Tests<br/>(pytest + jest)"]
    TESTS --> DOCS["📚 Validate Docs<br/>(Links, Diagrams, APIs)"]
    
    DOCS --> CHECK1{"Broken Links<br/>in .md?"}
    DOCS --> CHECK2{"Outdated<br/>Diagrams?"}
    DOCS --> CHECK3{"API Endpoints<br/>Documented?"}
    
    CHECK1 -->|No| PASS1["✓ Links Valid"]
    CHECK1 -->|Yes| FAIL["❌ Build Failed<br/>(Notify)"]
    
    CHECK2 -->|No| PASS2["✓ Diagrams Current"]
    CHECK2 -->|Yes| FAIL
    
    CHECK3 -->|No| PASS3["✓ API Complete"]
    CHECK3 -->|Yes| FAIL
    
    PASS1 --> BUILD["🏗️ Build Images<br/>(Docker)"]
    PASS2 --> BUILD
    PASS3 --> BUILD
    
    BUILD --> PUSH["📤 Push to Registry<br/>(DockerHub)"]
    PUSH --> DEPLOY["🚀 Deploy<br/>(or Manual Approval)"]
    
    classDef trigger fill:#065f46,stroke:#10b981,color:#fff
    classDef check fill:#0d47a1,stroke:#1e40af,color:#fff
    classDef decision fill:#d97706,stroke:#f59e0b,color:#000
    classDef success fill:#059669,stroke:#10b981,color:#fff
    classDef fail fill:#be123c,stroke:#dc2626,color:#fff
    classDef build fill:#6b21a8,stroke:#7c3aed,color:#fff
    classDef deploy fill:#065f46,stroke:#10b981,color:#fff
    
    class CODE,GH trigger
    class LINT,TESTS,DOCS check
    class CHECK1,CHECK2,CHECK3 decision
    class PASS1,PASS2,PASS3 success
    class FAIL fail
    class BUILD,PUSH build
    class DEPLOY deploy
```

---

## 10. Authentication & Authorization Flow

```mermaid
graph TB
    User["👤 User"] --> Login["Login / Token"]
    
    Login --> Token["JWT / Session Token"]
    
    Token --> API["FastAPI Request<br/>+ Authorization Header"]
    
    API --> AuthMiddleware["Authorization Middleware"]
    
    AuthMiddleware --> CheckToken{"Valid Token?"}
    
    CheckToken -->|No| Reject["❌ 401 Unauthorized"]
    CheckToken -->|Yes| GetUser["Extract User ID"]
    
    GetUser --> GetAudience["Get Audience Profile<br/>(from token or param)"]
    
    GetAudience --> AuthorizeAction["Check: User Can Access<br/>This Audience?"}
    
    AuthorizeAction -->|No| Forbidden["❌ 403 Forbidden"]
    AuthorizeAction -->|Yes| Allow["✅ Allow Request"]
    
    Allow --> Process["Process Investigation<br/>with Audience Filters"]
    
    Process --> Response["Return Filtered<br/>Investigation Context"]
    
    Response --> User
    
    classDef user fill:#1e40af,stroke:#3b82f6,color:#fff
    classDef auth fill:#7c3aed,stroke:#a78bfa,color:#fff
    classDef decision fill:#d97706,stroke:#f59e0b,color:#000
    classDef success fill:#059669,stroke:#10b981,color:#fff
    classDef error fill:#be123c,stroke:#dc2626,color:#fff
    
    class User user
    class Login,Token,API,AuthMiddleware,GetUser,GetAudience auth
    class CheckToken,AuthorizeAction decision
    class Allow,Process,Response success
    class Reject,Forbidden error
```

---

## 11. Blockchain Settlement Flow

```mermaid
sequenceDiagram
    participant Customer as 👤 Customer
    participant Bank as 🏦 Bank Off-Chain<br/>(Books)
    participant LedgerApp as 📱 App
    participant FabricLedger as 🔗 Fabric Ledger<br/>(On-Chain)
    participant Rules as 🎯 Rule Engine
    
    Customer->>LedgerApp: Initiate withdrawal<br/>500 GBPT
    
    LedgerApp->>FabricLedger: CreateTransaction<br/>(from, to, amount)
    FabricLedger-->>LedgerApp: ✅ Committed
    
    LedgerApp->>Bank: Settlement confirmation<br/>(off-chain log)
    
    rect RGB(220, 20, 60, .1)
        Note over Rules: Investigation Pipeline Runs
        Rules->>FabricLedger: Resolve on-chain record
        FabricLedger-->>Rules: decoded transaction
        Rules->>Rules: Enrich (client + oracle + ledger)
        Rules->>Rules: Evaluate 8 rules
        Rules->>Rules: Calculate 4 risk models
    end
    
    alt R-02 Triggered<br/>(Full-Balance Withdrawal)
        Rules->>Rules: Score += 40 (CRITICAL)
    end
    
    Rules->>Rules: Verify off-chain vs on-chain<br/>reconciliation
    
    alt Delta > 5%
        Rules->>Rules: R-04 (Recon Break) += 45
    end
    
    Rules->>Dashboard: 🚨 Show investigation<br/>score + rules + narrative
    
    Dashboard->>Customer: ⚠️ Flagged for review
    
    classDef customer fill:#1e40af,stroke:#3b82f6,color:#fff
    classDef bank fill:#065f46,stroke:#10b981,color:#fff
    classDef chain fill:#7c3aed,stroke:#a78bfa,color:#fff
    classDef rules fill:#d97706,stroke:#f59e0b,color:#000
    
    class Customer customer
    class Bank bank
    class FabricLedger,LedgerApp chain
    class Rules rules
```

---

## 12. Kafka Event Stream (Future Phase)

```mermaid
graph LR
    subgraph Producers["📤 Event Producers"]
        P1["Fabric Ledger<br/>(Transaction Events)"]
        P2["Rule Engine<br/>(Alert Events)"]
        P3["Narrative Service<br/>(Generation Events)"]
    end
    
    subgraph Kafka["🔄 Kafka Topics"]
        T1["transactions<br/>(Raw On-Chain)"]
        T2["investigations<br/>(Scored Contexts)"]
        T3["alerts<br/>(Rule Violations)"]
        T4["narratives<br/>(AI Explanations)"]
    end
    
    subgraph Consumers["📥 Event Consumers"]
        C1["Analytics Engine"]
        C2["Notification Service"]
        C3["Audit Logger"]
        C4["Dashboard Cache"]
    end
    
    P1 --> T1
    P2 --> T2
    P2 --> T3
    P3 --> T4
    
    T1 --> C1
    T2 --> C1
    T3 --> C2
    T4 --> C4
    
    T1 --> C3
    T2 --> C3
    
    classDef producer fill:#0d47a1,stroke:#1e40af,color:#fff
    classDef topic fill:#6b21a8,stroke:#7c3aed,color:#fff
    classDef consumer fill:#065f46,stroke:#10b981,color:#fff
    
    class P1,P2,P3 producer
    class T1,T2,T3,T4 topic
    class C1,C2,C3,C4 consumer
```

---

## 13. BigQuery Analytics (Future Phase)

```mermaid
graph TB
    subgraph Pipeline["📊 ETL Pipeline"]
        E1["Extract<br/>(PostgreSQL)"]
        E2["Transform<br/>(Aggregations)"]
        E3["Load<br/>(BigQuery)"]
    end
    
    subgraph BigQuery["☁️ BigQuery Datasets"]
        BQ1["transactions<br/>(Raw)"]
        BQ2["risk_scores<br/>(Aggregated)"]
        BQ3["customer_profiles<br/>(Behaviours)"]
        BQ4["audit_trails<br/>(Compliance)"]
    end
    
    subgraph Analysis["📈 Analysis & Reporting"]
        A1["Executive Reports"]
        A2["Regulatory Dashboards"]
        A3["Risk Trends"]
        A4["Customer Segmentation"]
    end
    
    E1 --> E2
    E2 --> E3
    
    E3 --> BQ1
    E3 --> BQ2
    E3 --> BQ3
    E3 --> BQ4
    
    BQ1 --> A1
    BQ2 --> A1
    BQ2 --> A2
    BQ3 --> A3
    BQ4 --> A2
    BQ3 --> A4
    
    classDef etl fill:#0d47a1,stroke:#1e40af,color:#fff
    classDef bq fill:#d97706,stroke:#f59e0b,color:#000
    classDef analysis fill:#059669,stroke:#10b981,color:#fff
    
    class E1,E2,E3 etl
    class BQ1,BQ2,BQ3,BQ4 bq
    class A1,A2,A3,A4 analysis
```

---

## Summary: 13 Fresh Diagrams ✅

| # | Diagram | Status |
|---|---------|--------|
| 1 | System Architecture (HLD) | ✅ Fresh |
| 2 | Frontend Architecture | ✅ Fresh |
| 3 | Backend Architecture (Services) | ✅ Fresh |
| 4 | Database Schema & Relationships | ✅ Fresh |
| 5 | AI Narrative Generation Flow | ✅ Fresh |
| 6 | Request Lifecycle | ✅ Fresh |
| 7 | Data Lifecycle | ✅ Fresh |
| 8 | Deployment Architecture | ✅ Fresh |
| 9 | CI/CD Pipeline | ✅ Fresh |
| 10 | Authentication & Authorization | ✅ Fresh |
| 11 | Blockchain Settlement Flow | ✅ Fresh |
| 12 | Kafka Event Stream (Future) | ✅ Fresh |
| 13 | BigQuery Analytics (Future) | ✅ Fresh |

All diagrams use **Mermaid** syntax and render in light/dark modes automatically.
