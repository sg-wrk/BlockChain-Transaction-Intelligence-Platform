# Setup and Operations

## Quick Start (5 Minutes)

### Prerequisites

- **Docker Desktop** (Docker + Docker Compose)
- **Node.js 20+** (includes npm)
- **Python 3.12+** (if running backend locally)
- **Git**
- **16 GB RAM** recommended

### Steps

1. **Clone repository and navigate to project root**
   ```bash
   git clone <repo-url>
   cd blockbusters-lbg-hack2026
   ```

2. **Copy environment template to .env**
   ```bash
   cp .env.example .env
   ```

3. **Start the full stack**
   ```bash
   docker compose up -d --build
   ```
   This starts:
   - PostgreSQL (data warehouse)
   - Redis (caching)
   - Hyperledger Fabric (blockchain layer)
   - Backend FastAPI server
   - Frontend Next.js dashboard

4. **Check backend health**
   ```bash
   curl http://localhost:8000/api/health
   ```
   Response should show status: "healthy"

5. **Generate enterprise demo dataset** (recommended, ~30 seconds)
   ```bash
   docker compose exec backend python -m app.scripts.generate_enterprise_dataset --anchor 2026-07-25
   ```
   Creates: 17 customers, 28 on-Fabric transactions, 348 off-chain history rows, enterprise manifest

6. **Seed transactions to Fabric** (one-time setup)
   ```bash
   docker compose exec backend python -m app.scripts.seed_fabric
   ```
   Commits all transactions to Hyperledger Fabric ledger and creates wallets

7. **Ingest warehouse history** (analytics pipeline)
   ```bash
   docker compose exec backend python -m app.scripts.ingest_warehouse
   ```
   Evaluates all 8 rules, scores risk, writes to PostgreSQL

8. **Open dashboard**
   ```
   http://localhost:3000
   ```

9. **Try hash lookups**
   - Search for: `0xseed002` (high-risk, cycling)
   - Or: `0x7eaecc82757f...` (critical, 2 rules)
   - Dashboard displays risk breakdown, triggered rules, narrative, PDF export option

**Success Criteria:**
- ✅ Dashboard loads
- ✅ Hash lookup returns risk score
- ✅ Audience switch updates narrative
- ✅ PDF export works

---

## Environment Variables Reference

Complete documentation of all 12 environment variables. Most have sensible defaults; customize only when needed.

### Quick Reference Table

| Variable | Default | Category | Purpose |
|----------|---------|----------|---------|
| `FABRIC_GATEWAY_URL` | `http://fabric-gateway:3001` | Blockchain | Hyperledger Fabric REST gateway |
| `DATABASE_URL` | `postgresql://postgres:postgres@postgres:5432/bti` | Storage | PostgreSQL connection |
| `WAREHOUSE_MODE` | `postgres` | Storage | Backend choice (postgres or jsonl) |
| `GEMINI_API_KEY` | (unset) | AI | Google Gemini Flash API key |
| `AI_PROVIDER` | `gemini` | AI | Narrative provider (gemini or disabled) |
| `AI_MODEL` | `gemini-2.0-flash` | AI | Gemini model version |
| `CACHE_MODE` | `redis` | Performance | Narrative cache (redis or none) |
| `REDIS_URL` | `redis://redis:6379` | Performance | Redis connection string |
| `ALLOWED_ORIGINS` | `http://localhost:3000` | API Security | CORS allowed origins |
| `LOG_LEVEL` | `INFO` | Logging | Verbosity level |
| `POSTGRES_PASSWORD` | `postgres` | Storage | Database password (Docker-only) |
| `CACHE_TTL` | `3600` | Performance | Narrative cache time-to-live (seconds) |

---

## Detailed Configuration

### 1. FABRIC_GATEWAY_URL

**Default:** `http://fabric-gateway:3001`

Hyperledger Fabric REST gateway endpoint.

**When to Change:**
- Remote Fabric network: `https://fabric.example.com:3001`
- Custom Docker networking: `http://my-gateway:3001`
- Load balancer: `https://lb.example.com/fabric`

**Fallback:** If unreachable, backend switches to offline mode using sample data.

### 2. DATABASE_URL

**Default:** `postgresql://postgres:postgres@postgres:5432/bti`

PostgreSQL connection string.

**Format:** `postgresql://[user]:[password]@[host]:[port]/[database]`

**When to Change:**
- External database: `postgresql://admin:pass@db.example.com:5432/bti`
- SSL required: Add `?sslmode=require`
- Different database name: Change `/bti` to `/my_db`

**Example (AWS RDS):**
```
DATABASE_URL=postgresql://postgres:SecurePass@bti-prod.c9akciq32.us-east-1.rds.amazonaws.com:5432/bti
```

**Fallback:** If Postgres unreachable and `WAREHOUSE_MODE=jsonl`, writes to JSONL files instead.

### 3. WAREHOUSE_MODE

**Default:** `postgres`

**Options:**
- `postgres` (recommended) — Use PostgreSQL warehouse
- `jsonl` — Use line-delimited JSON files (lightweight testing)

**When to Change:**
- Local testing without database: `WAREHOUSE_MODE=jsonl`
- High-performance reporting: Keep `postgres`

**Fallback:** If `WAREHOUSE_MODE=postgres` but database is down, auto-switches to `jsonl`.

### 4. GEMINI_API_KEY

**Default:** (unset/empty)

Google Gemini Flash 2.0 API key for AI narrative generation.

**Optional** — If not set, system uses deterministic template narratives.

**How to Get:**
1. Visit: https://aistudio.google.com/app/apikeys
2. Click "Create API Key"
3. Copy the key (format: `AIzaSyC...`)
4. Add to `.env` file

**Example:**
```
GEMINI_API_KEY=AIzaSyC2a7d1b3c4e5f6g7h8i9j0k1l2m3n4o5p
```

**Cost & Limits:**
- Free tier: ~1 million input tokens/month (~5,000 narratives)
- No credit card required
- No surprises: Stops if you exceed free tier; system falls back to templates

**Fallback:** If key missing or API unreachable, backend uses template narratives.

### 5. AI_PROVIDER

**Default:** `gemini`

Which AI service to use for narratives.

**Options:**
- `gemini` — Google Gemini Flash 2.0 (requires GEMINI_API_KEY)
- `disabled` — Force template-only mode (no API calls)

**When to Change:**
- Offline environments: `AI_PROVIDER=disabled`
- Testing without API: `AI_PROVIDER=disabled`

**Fallback:** If `AI_PROVIDER=gemini` but API fails, backend uses templates.

### 6. AI_MODEL

**Default:** `gemini-2.0-flash`

Gemini model version.

**Options:**
- `gemini-2.0-flash` (recommended) — Latest, fastest
- `gemini-1.5-flash` — Older, smaller, lower cost
- `gemini-pro` — Larger, more capable, slower

**When to Change:**
- Cost control: `gemini-1.5-flash`
- Highest quality: `gemini-pro`

### 7. CACHE_MODE

**Default:** `redis`

**Options:**
- `redis` (recommended) — Use Redis cache for narratives
- `none` — No caching; compute fresh every time

**Performance Impact:**
- Cached: ~500ms per lookup
- Fresh: ~2–5s with Gemini API

**When to Change:**
- Testing without Redis: `CACHE_MODE=none`
- High-traffic: Keep `redis`
- Development/debugging: Can use `none`

**Fallback:** If Redis unreachable and `CACHE_MODE=redis`, auto-switches to `none`.

### 8. REDIS_URL

**Default:** `redis://redis:6379`

Redis connection string format: `redis://[password@][host]:[port]/[db]`

**When to Change:**
- External Redis: `redis://redis.example.com:6379`
- With password: `redis://:MyPassword@redis.example.com:6379`
- Different database: `redis://redis:6379/1`

**Example (Production):**
```
REDIS_URL=redis://:SecurePassword@cache-prod.example.com:6379
```

**Fallback:** If unreachable, backend switches to `CACHE_MODE=none`.

### 9. ALLOWED_ORIGINS

**Default:** `http://localhost:3000`

CORS allowed origins (comma-separated).

**When to Change:**
- Multiple frontends: `http://localhost:3000,https://app.example.com,https://staging.example.com`
- Production: `https://bti.example.com`

**Example (Staging + Production):**
```
ALLOWED_ORIGINS=http://localhost:3000,https://staging-bti.example.com,https://bti.example.com
```

**Security Note:** Restrict to only the front-end URLs you control.

### 10. LOG_LEVEL

**Default:** `INFO`

**Options:** DEBUG | INFO | WARNING | ERROR

- **DEBUG** — Very verbose; traces every rule, every query
- **INFO** — Key events (startup, seeding, request count, errors)
- **WARNING** — Only warnings and errors
- **ERROR** — Only errors

**When to Change:**
- Troubleshooting: `LOG_LEVEL=DEBUG`
- Production: `LOG_LEVEL=WARNING` or `ERROR`

**Logs Location:**
```bash
# Docker
docker compose logs backend --follow

# Local
stdout (printed to terminal)
```

### 11. POSTGRES_PASSWORD

**Default:** `postgres`

Database password for Postgres inside Docker (Docker-only).

**When to Change:**
- Production Docker: `POSTGRES_PASSWORD=MySecureRandomPassword123!`
- Local development: Leave as default

**Security Note:** In production, use a strong password and store in a secrets manager.

### 12. CACHE_TTL

**Default:** `3600` (1 hour)

Narrative cache time-to-live in seconds.

**When to Change:**
- Short-lived data: `CACHE_TTL=300` (5 minutes)
- Stable data: `CACHE_TTL=86400` (24 hours)
- No cache: `CACHE_MODE=none`

---

## Configuration Examples

### Local Development (No AI, No External Services)

```bash
# .env file
GEMINI_API_KEY=              # Leave empty (uses templates)
AI_PROVIDER=disabled
WAREHOUSE_MODE=jsonl
CACHE_MODE=none
LOG_LEVEL=DEBUG
```

### Staging Deployment (With AI)

```bash
# .env file
GEMINI_API_KEY=AIzaSyC...your_key...
ALLOWED_ORIGINS=https://staging-bti.example.com
FABRIC_GATEWAY_URL=https://fabric-staging.example.com:3001
DATABASE_URL=postgresql://staging_user:password@staging-db.example.com:5432/bti
LOG_LEVEL=INFO
```

### Production Deployment (Full Security)

```bash
# .env file (use secrets manager)
GEMINI_API_KEY=$(aws secretsmanager get-secret-value --secret-id gemini-key)
ALLOWED_ORIGINS=https://bti.example.com
FABRIC_GATEWAY_URL=https://fabric-prod.example.com:3001
DATABASE_URL=$(aws secretsmanager get-secret-value --secret-id db-url)
WAREHOUSE_MODE=postgres
CACHE_MODE=redis
REDIS_URL=$(aws secretsmanager get-secret-value --secret-id redis-url)
LOG_LEVEL=WARNING
POSTGRES_PASSWORD=$(aws secretsmanager get-secret-value --secret-id db-password)
```

---

## Loading Environment Variables

### Docker Compose (Default)

Create `.env` file in project root:

```bash
# .env
GEMINI_API_KEY=AIzaSyC...
ALLOWED_ORIGINS=https://app.example.com
DATABASE_URL=postgresql://...
```

Docker Compose automatically loads it:

```bash
docker compose up -d --build
```

### Kubernetes / ECS (Secrets Manager)

```yaml
# AWS ECS task definition
environment:
  - name: GEMINI_API_KEY
    valueFrom:
      secretsManagerSecret: arn:aws:secretsmanager:...
  - name: DATABASE_URL
    valueFrom:
      secretsManagerSecret: arn:aws:secretsmanager:...
```

### Local Python Development

```bash
# Shell
export GEMINI_API_KEY=AIzaSyC...
export DATABASE_URL=postgresql://...

# Then run
python -m uvicorn app.main:app --reload
```

---

## Validation & Health Checks

### Check Configuration

```bash
# See loaded environment
docker compose exec backend python -c "from app.config import settings; print(settings)"

# Or via API
curl http://localhost:8000/api/ai-status
curl http://localhost:8000/api/health
```

### Service Health

```bash
# All services
docker compose ps

# Backend logs
docker compose logs backend --follow

# Frontend logs
docker compose logs frontend --follow

# Fabric gateway
curl http://localhost:3001/health

# PostgreSQL
docker compose exec postgres pg_isready -U postgres

# Redis
docker compose exec redis redis-cli ping
```

---

## Troubleshooting

### Docker Does Not Start

**Problem:** Docker Compose fails to start containers

**Solution:**
1. Verify Docker Desktop is running
2. Check that ports are free:
   ```bash
   # Windows PowerShell
   Get-NetTCPConnection -State Listen | Where-Object {$_.LocalPort -in 3000, 3001, 8000, 5432, 6379}
   ```
3. If errors persist, retry:
   ```bash
   docker compose down --volumes
   docker compose up -d --build
   ```

### npm Command Not Found

**Problem:** `npm` command doesn't work after installing Node.js

**Solution:**
1. Install Node.js 20+ from https://nodejs.org
2. Open a **new terminal** to refresh PATH
3. Verify: `node -v` and `npm -v`

### Backend Cannot Connect to Database

**Problem:** Backend logs show `connection refused` errors

**Solution:**
1. Verify PostgreSQL container is healthy:
   ```bash
   docker compose exec postgres pg_isready -U postgres
   ```
2. Check `DATABASE_URL` in `.env`:
   ```bash
   cat .env | grep DATABASE_URL
   ```
3. If using external database, ensure it's reachable:
   ```bash
   psql postgresql://user:pass@host:5432/bti -c "SELECT 1"
   ```

### Hash Lookup Fails

**Problem:** Dashboard shows "Transaction not found"

**Solution:**
1. Verify Fabric gateway is connected:
   ```bash
   curl http://localhost:3001/health
   ```
2. Verify seed script was executed:
   ```bash
   docker compose logs backend | grep "seed"
   ```
3. Confirm transaction hash exists in seeded scenarios:
   ```bash
   cat sample_data/scenarios/transactions.json | grep "0xseed"
   ```
4. Try a known hash: `0xseed001`, `0xseed002`, `0xseed003`

### Narrative Generation Fails

**Problem:** Narratives show as empty or "N/A"

**Solution:**
1. Check `GEMINI_API_KEY` is set:
   ```bash
   docker compose exec backend python -c "from app.config import settings; print(settings.GEMINI_API_KEY)"
   ```
2. Verify `AI_PROVIDER` is not `disabled`:
   ```bash
   curl http://localhost:8000/api/ai-status
   ```
3. If Gemini unavailable, system automatically uses templates (expected behavior)

### Frontend Shows Empty Data

**Problem:** Dashboard loads but shows no transaction data

**Solution:**
1. Verify backend endpoint works:
   ```bash
   curl http://localhost:8000/api/investigations/0xseed001 -X POST
   ```
2. Check frontend environment:
   ```bash
   # In frontend/.env.local
   NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
   ```
3. Check browser console for errors (F12 → Console tab)
4. Verify CORS is configured:
   ```bash
   docker compose exec backend python -c "from app.config import settings; print(settings.ALLOWED_ORIGINS)"
   ```

### High Memory Usage

**Problem:** Docker containers consuming too much memory

**Solution:**
1. Lower log level:
   ```bash
   LOG_LEVEL=WARNING  # Instead of DEBUG
   ```
2. Disable caching:
   ```bash
   CACHE_MODE=none
   ```
3. Limit docker resource allocation in `docker-compose.yml`:
   ```yaml
   services:
     backend:
       deploy:
         resources:
           limits:
             memory: 2G
   ```

### Port Already in Use

**Problem:** `Port X is already allocated` error

**Solution:**
1. Find process using port:
   ```bash
   # Windows
   Get-NetTCPConnection -LocalPort 3000 -State Listen | Select-Object -ExpandProperty OwningProcess
   
   # Linux/Mac
   lsof -i :3000
   ```
2. Kill process or change port in `.env`
3. Restart: `docker compose up -d`

---

## Related Documentation

- [README.md](../README.md) — Quick start and overview
- [01-ARCHITECTURE.md](01-ARCHITECTURE.md) — System design
- [04-API-REFERENCE.md](04-API-REFERENCE.md) — API documentation
- [SETUP.md](../SETUP.md) — Detailed setup guide

---

**Status:** ✅ Complete  
**Last Updated:** July 2026  
**Coverage:** Environment variables, quick start, troubleshooting
