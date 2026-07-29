# Complete Setup Guide — BlockVision

A comprehensive, copy-paste-friendly walkthrough from zero to fully running system. Whether you've never used Docker, never heard of blockchain, or are setting up for the first time—this guide takes you through every step.

> **TL;DR** If you've done this before: Skip to §6 or §10 (The whole thing, start to finish).

## Fastest Path (Single Script)

If you want one guided flow (pre-checks, Docker startup, Fabric checks, dataset, seed, ingest, smoke test), run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File infrastructure/scripts/full-infra-setup.ps1
```

Useful flags:

```powershell
# Skip rebuild when images are already present
powershell -NoProfile -ExecutionPolicy Bypass -File infrastructure/scripts/full-infra-setup.ps1 -SkipBuild

# Run only infra startup and health checks (no data actions)
powershell -NoProfile -ExecutionPolicy Bypass -File infrastructure/scripts/full-infra-setup.ps1 -SkipDataset -SkipSeed -SkipIngest -SkipSmokeTest
```

---

## Table of Contents

1. [What You're About to Run](#1-what-youre-about-to-run)
2. [Prerequisites (Install Once)](#2-prerequisites-install-once)
3. [Get the Code](#3-get-the-code)
4. [Get Gemini Flash API Key (Optional but Recommended)](#4-get-gemini-flash-api-key-optional-but-recommended)
5. [Create Your Environment File](#5-create-your-environment-file)
6. [Start All Services](#6-start-all-services)
7. [Create Wallets & Seed Transactions](#7-create-wallets--seed-transactions)
8. [Run Analytics Ingestion](#8-run-analytics-ingestion-rules--risk-scoring)
9. [Open the Dashboard](#9-open-the-dashboard)
10. [The Whole Thing, Start to Finish](#10-the-whole-thing-start-to-finish)
11. [Troubleshooting](#11-troubleshooting)
12. [Stopping & Restarting](#12-stopping--restarting)
13. [Advanced Usage](#13-advanced-usage)

---

## 1. What You're About to Run

The entire system runs as a set of Docker containers started by a single file (`docker-compose.yml`). You never install Python, Node, Postgres, or Fabric by hand—Docker does it all for you.

### Service Breakdown

| Service          | What it is                                   | URL / Port | Inside Docker |
| --- | --- | --- | --- |
| `fabric-network` | Hyperledger Fabric ledger (single container) | http://localhost:8080 | Microfab |
| `fabric-gateway` | REST bridge that hides Fabric complexity     | http://localhost:3001/health | Node.js Express |
| `postgres`       | Analytics warehouse database                 | localhost:5432 | PostgreSQL 16 |
| `redis`          | Cache for narratives and rule execution      | localhost:6379 | Redis 7 |
| `backend`        | FastAPI — rules, risk scoring, narrative API | http://localhost:8000 | Python 3.12 |
| `frontend`       | Next.js dashboard                            | http://localhost:3000 | Node.js 20 |

### Data Flow (Simplified)

```
Sample Transactions + Wallets → Fabric Ledger → Backend Rules Engine → Risk Scores
                                   (on-chain)      (deterministic)       (warehouse)
                                                                             ↓
                                                                    Dashboard + Reports
```

---

## 2. Prerequisites (Install Once)

### A. Docker Desktop

**This is the only hard requirement.**

- **Windows/macOS:** https://www.docker.com/products/docker-desktop/
- **Linux:** https://docs.docker.com/engine/install/

After installing:
1. **Start Docker Desktop** and wait until it says **"Engine running"**
2. **Go to Settings → Resources**
3. Give it **at least 8 GB RAM** (AI narratives need memory). **4+ CPUs** recommended.
4. Click "Apply & Restart"

### B. Git

**To clone the repository:**

- https://git-scm.com/downloads
- Install with defaults, open a new PowerShell/terminal after

### C. That's It!

You do **not** need to install:
- Python ✅ (Docker installs it)
- Node.js ✅ (Docker installs it)
- PostgreSQL ✅ (Docker installs it)
- Redis ✅ (Docker installs it)
- Hyperledger Fabric ✅ (Docker installs it)

**Disk space:** ~6 GB free (Docker images)

---

## 3. Get the Code

Open PowerShell (or terminal) and run:

```powershell
git clone <your-repo-url> blockbusters-lbg-hack2026
cd blockbusters-lbg-hack2026
```

Replace `<your-repo-url>` with your repository URL (e.g., `https://github.com/yourorg/blockbusters-lbg-hack2026.git`).

You now have the full project. Verify by running:

```powershell
ls  # Should show: backend, frontend, docs, docker-compose.yml, SETUP.md, etc.
```

---

## 4. Get Gemini Flash API Key (Optional but Recommended)

The dashboard uses Google Gemini Flash 2.0 to generate audience-specific narratives in plain English. It's **optional**—if you don't provide a key, the system automatically uses deterministic template narratives (identical structure, just without AI flavor).

### Step 1: Get a Free API Key (No Credit Card Required)

1. Visit: https://aistudio.google.com/app/apikeys
2. Click **"Create API Key"**
3. Select or create a new project (if prompted)
4. Copy the key that appears

### Step 2: You Now Have These Benefits

- **Free tier:** ~1 million input tokens/month = thousands of narratives
- **No setup:** Just one key, instant activation
- **No surprises:** Google stops if you exceed free tier; system falls back to templates

### Step 3: Why Use It?

**With Gemini:**
```
"The customer initiated a significant GBPT withdrawal (499,000) outside normal 
business hours on a weekend, raising red flags for potential cycling patterns 
and concentration risk. Recommend escalation to the AML team for immediate review."
```

**Without (template fallback):**
```
"High-risk transaction detected. Rule R02 (cycling) and R05 (high-value) triggered. 
Risk score: 65/100. Manual review recommended."
```

Both convey the same facts; Gemini just explains them in more business context.

---

## 5. Create Your Environment File

The app ships with sensible defaults, so `.env` is **optional**—but creating it lets you set your Gemini API key and customize settings later.

### Step 1: Copy the Example

```powershell
Copy-Item .env.example .env
```

### Step 2: (Optional) Add Your Gemini API Key

Open `.env` in any text editor (Notepad, VS Code, etc.):

```bash
# Look for this line (should be commented or empty):
# GEMINI_API_KEY=

# Uncomment and paste your key:
GEMINI_API_KEY=AIzaSyC...(your_key_here)
```

### Step 3: Verify Fabric Gateway URL

Find this line in `.env`:

```bash
FABRIC_GATEWAY_URL=http://fabric-gateway:3001
```

Leave everything else as default.

### Default Environment Variables

| Variable | Default | What It Means |
|---|---|---|
| `FABRIC_GATEWAY_URL` | `http://fabric-gateway:3001` | How backend reaches Fabric |
| `DATABASE_URL` | `postgresql://postgres:postgres@postgres:5432/bti` | Analytics warehouse |
| `WAREHOUSE_MODE` | `postgres` | Store analytics in PostgreSQL |
| `GEMINI_API_KEY` | (empty) | AI narratives (you add this) |
| `ALLOWED_ORIGINS` | `http://localhost:3000` | Who can call the API |
| `CACHE_MODE` | `redis` | Use Redis for narrative cache |
| `REDIS_URL` | `redis://redis:6379` | Redis connection |

**Leave all others as-is.** They work out of the box.

## 5a. Complete Environment Variables Reference

All 12 environment variables are documented below. Most have sensible defaults, but you may want to customize:

### Core Blockchain & Storage

| Variable | Default | Purpose | When to Change |
|---|---|---|---|
| `FABRIC_GATEWAY_URL` | `http://fabric-gateway:3001` | REST endpoint for Hyperledger Fabric ledger | Only if you're using a remote Fabric network or custom Docker networking |
| `DATABASE_URL` | `postgresql://postgres:postgres@postgres:5432/bti` | PostgreSQL connection string for analytics warehouse | Only if you use an external database server instead of Docker |
| `WAREHOUSE_MODE` | `postgres` | Storage backend (postgres or jsonl) | Use `jsonl` for lightweight testing; keep `postgres` for production |

### AI & Narratives

| Variable | Default | Purpose | When to Change |
|---|---|---|---|
| `GEMINI_API_KEY` | (empty/unset) | Google Gemini Flash 2.0 API key (optional) | Set to enable AI narratives; leave blank to use deterministic templates |
| `AI_PROVIDER` | `gemini` | Narrative provider (gemini or disabled) | Set to `disabled` to force template-only mode (useful for testing offline) |
| `AI_MODEL` | `gemini-2.0-flash` | Gemini model version | Use `gemini-1.5-flash` for older deployments or cost control |

### Caching & Performance

| Variable | Default | Purpose | When to Change |
|---|---|---|---|
| `CACHE_MODE` | `redis` | Narrative cache backend (redis or none) | Set to `none` for testing without Redis; production uses `redis` |
| `REDIS_URL` | `redis://redis:6379` | Redis connection string | Only if using external Redis instead of Docker |

### API & Security

| Variable | Default | Purpose | When to Change |
|---|---|---|---|
| `ALLOWED_ORIGINS` | `http://localhost:3000` | CORS allowed origins (comma-separated) | Add more origins for staging/production (e.g., `http://localhost:3000,https://app.example.com`) |
| `LOG_LEVEL` | `INFO` | Logging verbosity (DEBUG, INFO, WARNING, ERROR) | Set to `DEBUG` for troubleshooting; use `WARNING` in production |
| `POSTGRES_PASSWORD` | `postgres` | Database password | Change for production deployments (Docker-only; ignored if using external DB) |

### Quick Examples

**Production Setup (with Gemini):**
```bash
GEMINI_API_KEY=AIzaSyC...your_key_here
ALLOWED_ORIGINS=http://localhost:3000,https://bti.example.com
WAREHOUSE_MODE=postgres
AI_PROVIDER=gemini
LOG_LEVEL=WARNING
```

**Local Testing (no Gemini, no Redis):**
```bash
GEMINI_API_KEY=        # Leave blank
AI_PROVIDER=disabled
CACHE_MODE=none
WAREHOUSE_MODE=jsonl
LOG_LEVEL=DEBUG
```

**See also:** [docs/05-SETUP-AND-OPERATIONS.md](docs/05-SETUP-AND-OPERATIONS.md) for detailed configuration guidance.

---
## 6. Start All Services (Build Docker Images)

From the project root directory:

```powershell
docker compose up -d --build
```

### What This Does

- **Builds the Docker images** for the backend (Python 3.12) and frontend (Node 20) from their `Dockerfile`s — the first run downloads base images and compiles dependencies, so it takes a few minutes.
- Pulls the ready-made images for `postgres`, `redis`, and the Hyperledger Fabric network.
- Starts all six services in the background (`-d`). They stay running even after you close the terminal.
- Re-run this exact command any time you change code or `Dockerfile`s to rebuild.

### Watch Services Come Up

In a new terminal, watch the containers:

```powershell
docker compose ps
```

Wait until you see:

| Service | Status | Expected |
|---|---|---|
| `postgres` | Up | **healthy** (after ~15 sec) |
| `redis` | Up | **healthy** (immediately) |
| `fabric-network` | Up | **healthy** (after ~30 sec) |
| `fabric-gateway` | Up | Running | (after fabric-network is healthy) |

- Check logs: `docker compose logs <service> --tail 50` (e.g., `docker compose logs backend --tail 50`)
- See §11 (Troubleshooting) for solutions

---

## 7. Generate Enterprise Dataset & Seed Transactions to Fabric

You now have the choice: use the lightweight **preserved seed transactions** (2 customers, 5 transactions) OR generate a full **enterprise demo dataset** (17 customers, 28 on-Fabric transactions incl. **23 curated records anyone can test**).

> **Where do commands run?** All three data commands run **inside the backend
> container** (`docker compose exec backend ...`). This needs no local Python and
> guarantees the generator, the Fabric seeder, and the ingestion all read/write the
> same `sample_data` inside the container. Run them in order and do **not** recreate
> the backend container in between.

### The three data stages (in order)

| Stage | Command | What it produces |
|---|---|---|
| 1. Generate | `generate_enterprise_dataset` | Sample records: 17 customers, 28 scenarios, **348 historical rows** |
| 2. Load to ledger | `seed_fabric` | Commits customers + 28 transactions to **Hyperledger Fabric** |
| 3. Ingest | `ingest_warehouse` | Loads **historical data** + runs 8 rules + risk scoring into PostgreSQL |

### Option A: Generate Enterprise Demo Dataset (Recommended for Hackathon)

Creates a deterministic UK corporate banking dataset with 17 customers, curated rule-triggering transactions, and 2–3 months of off-chain history:

```powershell
docker compose exec backend python -m app.scripts.generate_enterprise_dataset --anchor 2026-07-25
```

**What This Generates:**
- **17 Customers**: 10 UK corporates (c003–c012) + 5 HNWIs (h001–h005) + 2 preserved seeds (c001, c002)
- **28 On-Fabric Transactions**: 5 preserved seeds + 23 curated rule-triggering scenarios
- **348 Off-Chain History Rows**: 2–3 months of background transactions per customer
- **Enterprise Manifest**: `sample_data/generated/enterprise_manifest.json` with all 23 curated hashes and engineered rules

**Expected Output:**
```
Enterprise dataset generated
  Customers (registry) : 17
  Scenarios (total)    : 28
  On-Fabric curated    : 23
  Warehouse history    : 348
  Escrows              : 3
  Manifest             : sample_data/generated/enterprise_manifest.json
```

### Sample Curated Transactions (Demo Hashes)

After generation, these transactions are ready to investigate via the dashboard search box:

| Hash | Client | Rules | Risk |
|------|--------|-------|------|
| `0xseed002` | c001 | R-01, R-03 | HIGH |
| `0xseed004` | c001 | R-04, R-05, R-08 | **CRITICAL** (4 rules) |
| `0x7eaecc82757f...` | Meridian Property (c005) | R-01, R-02 | **CRITICAL** |
| `0x0eb86bfde7a9...` | Caledonia Legal (c006) | R-04, R-05, R-08 | **CRITICAL** |
| `0x29e07ac4d24d...` | Albion Insurance (c011) | R-02 | **CRITICAL** |
| `0x94734a1e564a...` | Sterling Asset Mgmt (c007) | R-03 | HIGH |

**Full list:** See `sample_data/generated/enterprise_manifest.json` → `fabric_demo_transactions`

### Option B: Use Existing Seed Transactions (Lightweight)

If you skip dataset generation, the system defaults to 2 customers (c001, c002) with 5 pre-built transactions (0xseed001–005).

---

### Now Seed to Hyperledger Fabric

Commit the transactions (either generated or preserved seed) to the Fabric ledger:

```powershell
docker compose exec backend python -m app.scripts.seed_fabric
```

**What This Does:**
- Creates **wallets per customer** (from `sample_data/client_registry.json`)
- Writes each **transaction asset** to Fabric ledger (from `sample_data/scenarios/transactions.json` or generated file)
- Returns on-chain transaction IDs and block numbers

**Expected Output:**
```
Fabric seed complete
Wallets created    : 17 (or 2 if using seed only)
Transactions seeded: 28 (or 5 if using seed only)
0xseed005 -> 0xabcd1357... (block: 3)
0x7eaecc82757f... -> 0x9876fedc... (block: 4)
```

If you see **"connected: false"** or **"gateway not responding"**:
- The Fabric network is still booting (give it 30 sec, network boot can be slow on first run)
- Or check Fabric health: `Invoke-RestMethod http://localhost:3001/health`
- **Don't worry:** The app works fully offline from sample files, so you can continue and re-seed later

---

## 8. Run Analytics Ingestion (Rules + Risk Scoring)


```powershell
docker compose exec backend python -m app.scripts.ingest_warehouse
```

### What This Does

1. Reads the transactions committed to Fabric (or sample files if offline)
2. Loads the **historical (off-chain) transaction window** per customer so the
   behaviour and contextual rules have real history to reason over
3. Evaluates **8 deterministic anomaly rules** (canonical definitions from
   `backend/app/rules/rules.yaml`):
   - **R-01 Off-Hours Activity** — transaction outside the customer's expected operating window
   - **R-02 Full-Balance Withdrawal** — amount ≥ 98% of available balance
   - **R-03 Multi-Tx Cycling** — ≥ 3 transactions supporting a cycling pattern in the history window
   - **R-04 Reconciliation Break** — a prior reconciliation-break pattern exists in the history window
   - **R-05 Unrecognised Oracle** — references an oracle not in the approved registry
   - **R-06 Near-Threshold Deposit** — amount > 95% of the customer's daily limit
   - **R-07 Duplicate PO Reference** — a duplicate purchase-order reference exists in the history window
   - **R-08 Mint Failure** — the associated mint / settlement leg failed
4. Scores **transaction risk** (0–100) from triggered current-transaction rules
5. Scores **historical behaviour risk** and **customer behaviour risk** (0–100) from the history window
6. Computes an **overall investigation risk** and writes everything to PostgreSQL so the dashboard has data

### Expected Output (enterprise dataset)

```
Ingestion complete
Transactions ingested : 28
Customers processed  : 17
History rows loaded  : 348
```

> If you skipped dataset generation and used the lightweight seeds, you'll see
> `Transactions ingested : 5` and `Customers processed : 2` instead.

---

## 9. Open the Dashboard

Now you have a working system! Open your browser to the dashboard:

```powershell
Start-Process http://localhost:3000
```

Or manually go to: **http://localhost:3000**

### What You'll See

1. **Audience Selector** (top-left): Choose your role (Compliance Officer, ORM, RM, Internal Auditor, External Auditor)
2. **Hash Lookup** (main): Paste a transaction ID and click Search
3. **Risk Summary**: 4 risk dimensions (Transaction, Historical, Customer, Overall)
4. **Triggered Rules**: Cards showing which rules fired and why
5. **Narrative**: Plain-English explanation (from Gemini or template)
6. **Recommendations**: Actionable steps (Escalate, Freeze, etc.)
7. **PDF Report**: Download button for detailed audit report

### Try a Demo Lookup

**High-risk transaction (good demo):** `0xseed002`

```powershell
# Via API (see full JSON response)
$result = Invoke-RestMethod -Uri "http://localhost:8000/api/investigations/0xseed002?audience=compliance_officer"
$result | ConvertTo-Json | Write-Host
```

**Expected result for `0xseed002`:**
- **Amount:** 499,000 GBPT (high)
- **Time:** Weekend, off-hours
- **Risk Score:** ~65/100
- **Triggered Rules:** R02, R05, R06
- **Narrative:** "Compliance Officer, this customer initiated a significant GBPT withdrawal (499,000) outside normal business hours on a weekend, which raised red flags for cycling patterns and concentration risk..."

---

## 10. The Whole Thing, Start to Finish

If you've skipped ahead, here's the complete automation:

```powershell
# 1. Clone
git clone <your-repo-url> blockbusters-lbg-hack2026
cd blockbusters-lbg-hack2026

# 2. Copy environment (add your Gemini key if you have one)
Copy-Item .env.example .env
# Edit .env and add: GEMINI_API_KEY=your_key (optional)

# 3. Build images + start all services (takes ~2 min on first run)
docker compose up -d --build

# 4. Wait for postgres + fabric-network to be healthy
Start-Sleep -Seconds 30
docker compose ps  # Verify postgres + fabric-network show "healthy"

# 5. Generate enterprise demo dataset (17 customers, 28 txns, 348 history rows)
docker compose exec backend python -m app.scripts.generate_enterprise_dataset --anchor 2026-07-25

# 6. Load customers + transactions onto Hyperledger Fabric
docker compose exec backend python -m app.scripts.seed_fabric

# 7. Ingest historical data + run rules + risk scoring into PostgreSQL
docker compose exec backend python -m app.scripts.ingest_warehouse

# 8. Open dashboard in browser
Start-Process http://localhost:3000

# 9. Try a demo lookup: paste 0xseed002 or 0x7eaecc82757f... into search
```

**Total time:** ~3–5 minutes from `git clone` to running dashboard.

### Key URLs (after setup)

| What | URL |
|---|---|
| **Frontend dashboard** | http://localhost:3000 |
| **Backend API root** | http://localhost:8000 |
| **Backend Swagger / API docs** | http://localhost:8000/docs |
| **Backend health** | http://localhost:8000/api/health |
| **Fabric gateway health** | http://localhost:3001/health |
| **Documentation site** (see §14) | http://localhost:4173 |

---

## 11. Troubleshooting

### Q: `docker compose up` fails immediately

**A:** Docker Desktop isn't running.

1. Start **Docker Desktop** (from Start menu or Spotlight)
2. Wait for **"Engine running"** status
3. Retry: `docker compose up -d --build`

---

### Q: Ports 3000 / 8000 / 5432 already in use

**A:** Something else is listening on that port.

**Option 1: Stop the conflicting service**

```powershell
# Find what's using port 3000 (example)
Get-NetTCPConnection -LocalPort 3000 | Select-Object OwningProcess
taskkill /PID <pid> /F
```

**Option 2: Use different ports**

Edit `docker-compose.yml`:

```yaml
services:
  frontend:
    ports:
      - "3001:3000"  # Changed from 3000 to 3001

  backend:
    ports:
      - "8001:8000"  # Changed from 8000 to 8001
```

Then restart: `docker compose up -d --build`

---

### Q: Fabric gateway shows `connected: false`

**A:** The Fabric network is still booting or hasn't deployed the smart contract.

**Check health:**

```powershell
Invoke-RestMethod http://localhost:3001/health
```

**If not healthy, wait 30 sec and retry.** Fabric can take 30–60 sec to boot on first run.

**Check logs:**

```powershell
docker compose logs fabric-network --tail 50
docker compose logs fabric-gateway --tail 50
```

**Don't worry:** The app works fully offline from sample files. You can demo with seed data even if Fabric is not connected. Re-seed once Fabric is healthy:

```powershell
docker compose exec backend python -m app.scripts.seed_fabric
```

---

### Q: `seed_fabric` script says "gateway not responding"

**A:** Fabric network isn't ready yet. Wait 30 sec and retry.

```powershell
# Wait 30 seconds
Start-Sleep -Seconds 30

# Retry
docker compose exec backend python -m app.scripts.seed_fabric
```

Or check Fabric status: `Invoke-RestMethod http://localhost:3001/health`

---

### Q: Dashboard shows empty results / no rules triggered

**A:** You haven't run the ingestion step yet.

```powershell
docker compose exec backend python -m app.scripts.ingest_warehouse
```

---

### Q: Narratives are empty or showing templates instead of AI text

**A:** Either Gemini API key is missing or the AI service is unreachable.

**Check AI status:**

```powershell
Invoke-RestMethod http://localhost:8000/api/ai-status
```

**Expected:**

```json
{
  "provider": "gemini",
  "model": "gemini-2.0-flash",
  "enabled": true,
  "status": "ready",
  "mode": "ai"
}
```

**If status is "template_fallback":** Either no key set or API is unreachable. The system still works—narratives just use templates (deterministic, no AI).

**Add your Gemini key:**

1. Edit `.env`: `GEMINI_API_KEY=your_key`
2. Restart backend: `docker compose restart backend`

---

### Q: Backend container crashes or won't start

**A:** Database migration failed or dependency issue.

**Check logs:**

```powershell
docker compose logs backend --tail 100
```

**Look for:**
- `"connection refused"` → Postgres isn't ready yet (wait 30 sec and retry)
- `"ImportError"` → Python dependency issue (rebuild: `docker compose up -d --build`)
- `"ModuleNotFoundError"` → Same as above

**Reset everything:**

```powershell
docker compose down -v       # Remove containers AND databases
docker compose up -d --build  # Rebuild from scratch
```

---

### Q: A service won't start

**A:** Inspect status and logs to find the failing service.

```powershell
docker compose ps
docker compose logs backend
```

Common fixes:
- Rules are imported correctly: `docker compose logs backend | grep -i "rule"`
- Database exists: `docker compose exec postgres psql -U postgres -l`
- See [docs/05-SETUP-AND-OPERATIONS.md](docs/05-SETUP-AND-OPERATIONS.md) for specific issues

---

### Q: PDF reports don't download

**A:** `reportlab` library may not be installed.

```powershell
docker compose exec backend pip install reportlab==4.2.2
```

Then retry report download from dashboard.

---

### Q: "Cannot connect to Docker daemon"

**A:** Docker daemon isn't running.

1. Start **Docker Desktop**
2. Wait for **"Engine running"**
3. Retry your command

---

### Q: Slow performance / high memory usage

**A:** Increase Docker resources.

1. Open **Docker Desktop** Settings
2. Go to **Resources**
3. Increase **Memory** to 10–12 GB (if you have it)
4. Increase **CPUs** to 6 (if you have it)
5. Click **Apply & Restart**

---

## 12. Stopping & Restarting

### Stop All Services (Keep Data)

```powershell
docker compose stop
```

Containers stop but data persists in volumes. Restart later with:

```powershell
docker compose start
```

---

### Remove Containers (Keep Data Volumes)

```powershell
docker compose down
```

Containers are removed but databases stay. Restart with:

```powershell
docker compose up -d
```

---

### Wipe Everything (Fresh Start)

```powershell
docker compose down -v
```

- `-v` deletes all data volumes (ledger, databases, cache)
- All data is gone; start fresh:

```powershell
docker compose up -d --build
docker compose exec backend python -m app.scripts.seed_fabric
docker compose exec backend python -m app.scripts.ingest_warehouse
```

---

## 13. Advanced Usage

### A. Run Frontend Dev Server Locally

Instead of using Docker's Next.js, run it on your machine for faster development cycles:

```powershell
cd frontend
npm install
npm run dev
```

Runs on `http://localhost:3000` and auto-reloads when you edit `.js` files. Connects to Docker backend at `http://localhost:8000`.

### B. Access Postgres Directly

Query the analytics warehouse directly:

```powershell
# Open psql shell
docker compose exec postgres psql -U postgres -d bti

# List tables
\dt

# View transactions ingested
SELECT tx_hash, customer_id, risk_score, timestamp FROM investigations LIMIT 5;

# Exit
\q
```

### C. Inspect Redis Cache

View cached narratives:

```powershell
docker compose exec redis redis-cli

# List all cached keys
KEYS *

# Get a cached narrative
GET narrative:0xseed002:compliance_officer

# Exit
EXIT
```

### D. Custom Sample Data

Add your own customers and transactions:

1. Edit `sample_data/client_registry.json` (add customers)
2. Edit `sample_data/scenarios/transactions.json` (add transactions)
3. Re-seed: `docker compose exec backend python -m app.scripts.seed_fabric`
4. Re-ingest: `docker compose exec backend python -m app.scripts.ingest_warehouse`

### E. Replay Investigations via API

```powershell
# Get full investigation for a transaction
$url = "http://localhost:8000/api/investigations/0xseed002"
$params = @{ audience = "compliance_officer" }
$result = Invoke-RestMethod -Uri $url -Body $params

# Export as JSON
$result | ConvertTo-Json | Out-File investigation_0xseed002.json

# List all anomalies
$anomalies = Invoke-RestMethod http://localhost:8000/api/anomalies
$anomalies.anomalies | ForEach-Object { $_.tx_hash }
```

### F. Force Narrative Regeneration (No Cache)

By default, narratives are cached for 24 hours. Force a fresh narrative:

```powershell
$body = @{
    tx_hash = "0xseed002"
    audience = "compliance_officer"
} | ConvertTo-Json

$result = Invoke-RestMethod -Uri "http://localhost:8000/api/narratives" `
  -Method Post `
  -Body $body `
  -ContentType "application/json"

$result.narrative
```

### G. View the Documentation Site Locally

The project ships an interactive docs site (HLD/LLD diagrams, data model, rules,
blockchain×bank explainers, enterprise model). It's a static site — no build step:

```powershell
cd docs-site
python -m http.server 4173
# then open http://localhost:4173
```

> Diagrams render client-side with Mermaid via CDN, so the first load needs an
> internet connection for the diagram library.

### H. Test the 23 Curated Sample Records

The enterprise dataset commits **23 curated, investigatable transactions** to
Hyperledger Fabric (plus the 5 preserved seeds). Every one is engineered to fire a
known combination of the 8 rules, so anyone can reproduce the same results.

**Get the full list of all 23 hashes and their engineered rules:**

```powershell
# Pretty-print the manifest generated by stage 1
docker compose exec backend python -c "import json; m=json.load(open('sample_data/generated/enterprise_manifest.json')); [print(t['hash'], '->', t['client_name'], t['engineered_rules']) for t in m['fabric_demo_transactions']]"
```

**Then test any hash** by pasting it into the dashboard search box at
http://localhost:3000, or via the API:

```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/investigations/<hash>?audience=compliance_officer" -Method Post
```

Start with the always-available seed hashes `0xseed002` (HIGH) and `0xseed004`
(CRITICAL, 4 rules) — they exist even without generating the enterprise dataset.

### I. Docker Commands Reference

For comprehensive Docker operations (logs, health checks, data loading, container
inspection, cleanup, troubleshooting), see [docs/DOCKER-COMMANDS.md](docs/DOCKER-COMMANDS.md).
It covers:
- Starting/stopping services
- Health checks and status
- Data loading (all 3 stages)
- Viewing logs (all services)
- Executing commands in containers
- Rebuilding images and restarting
- Performance monitoring
- Common troubleshooting scenarios

---

## Next Steps

- **Understand the rules?** Read [docs/02-RULES-AND-RISK.md](docs/02-RULES-AND-RISK.md)
- **Want API examples?** Read [docs/04-API-REFERENCE.md](docs/04-API-REFERENCE.md)
- **Curious about architecture?** Read [docs/01-ARCHITECTURE.md](docs/01-ARCHITECTURE.md)
- **More troubleshooting?** Read [docs/05-SETUP-AND-OPERATIONS.md](docs/05-SETUP-AND-OPERATIONS.md)

---

## 15. (Optional) Run Backend/Frontend Without Docker

Only if you want to hack on the code directly. **Docker is the supported path.**
You'll still want `postgres`, `redis`, and the Fabric services running from Docker
(`docker compose up -d postgres redis fabric-network fabric-gateway`).

**Backend**

```powershell
cd backend
python -m venv .venv
./.venv/Scripts/Activate.ps1
pip install -r requirements.txt
# Leave FABRIC_GATEWAY_URL unset to use the offline sample-file fallback
uvicorn app.main:app --reload --port 8000
```

**Frontend**

```powershell
cd frontend
npm install
npm run dev      # http://localhost:3000
```

---

## 16. Where Things Live

| Path                                             | What it is                              |
| ------------------------------------------------ | --------------------------------------- |
| `docker-compose.yml`                             | Starts every service                    |
| `backend/app/`                                   | FastAPI app, rules, risk, pipeline      |
| `backend/app/scripts/generate_enterprise_dataset.py` | Generates the 17-customer demo dataset |
| `backend/app/scripts/seed_fabric.py`             | Creates wallets + commits txns to Fabric |
| `backend/app/scripts/ingest_warehouse.py`        | Loads history + runs rules + risk       |
| `backend/app/rules/rules.yaml`                   | Canonical definitions for the 8 rules   |
| `frontend/`                                      | Next.js dashboard                       |
| `docs-site/`                                     | Interactive documentation site          |
| `infrastructure/fabric/chaincode/`              | The smart contract (chaincode)          |
| `infrastructure/fabric/gateway/`                | REST bridge to Fabric                   |
| `infrastructure/db/migrations/`                 | Database schema                         |
| `sample_data/`                                   | Seed customers, scenarios, ledger       |
| `sample_data/generated/enterprise_manifest.json` | The 23 curated demo hashes + rules      |

---

**Happy investigating! 🚀** Open http://localhost:3000 and explore.
