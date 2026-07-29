# Docker Commands Reference

All services run in Docker containers via `docker-compose.yml`. This guide consolidates all common and important Docker commands.

---

## Quick Start: Spin Up All Services

```bash
# Start all services in the background
docker compose up -d

# Start services and watch logs (foreground; Ctrl+C to detach)
docker compose up

# Bring down all services (data persists in volumes)
docker compose down

# Bring down all services AND DELETE volumes (clean slate)
docker compose down -v
```

---

## Service Health & Status

### Check Status of All Services
```bash
# Show running containers
docker compose ps

# Show all containers (including stopped)
docker compose ps -a

# Show detailed container info
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

### Health Check Each Service
```bash
# Fabric network (Microfab)
docker exec bti-fabric-network curl -sf http://localhost:8080/ak/api/v1/health

# Postgres database
docker exec bti-postgres pg_isready -U postgres -d bti

# Redis cache
docker exec bti-redis redis-cli ping

# Fabric gateway (expects 404 on root; 200 on /health if implemented)
curl -v http://localhost:3001/

# Backend FastAPI
curl http://localhost:8000/api/health

# Frontend (Next.js dev server or build)
curl http://localhost:3000/
```

### Wait for All Services to be Healthy
```bash
# Use compose to wait (checks only defined healthchecks)
docker compose up -d && sleep 30 && docker compose ps

# Manual health check loop (bash)
bash -c 'until curl -sf http://localhost:8000/api/health; do echo "Waiting for backend..."; sleep 2; done'
```

---

## Loading Data into Hyperledger Fabric

### Stage 1: Generate Sample Data
```bash
# Generate 23 sample on-chain transactions (stored in sample_data/ volume)
docker compose exec backend python -m app.scripts.generate_enterprise_dataset

# Output: Creates on-fabric scenarios (0xseed001 .. 0xseed023) in memory
```

### Stage 2: Seed Fabric Ledger
```bash
# Write all generated transactions to Hyperledger Fabric chaincode
docker compose exec backend python -m app.scripts.seed_fabric

# Output: Invokes transaction-intelligence chaincode; records tx_hash -> on-chain state
```

### Stage 3: Ingest History into Postgres Warehouse
```bash
# Query Fabric + compute rules + write to raw/stage/curated/audit warehouse schemas
docker compose exec backend python -m app.scripts.ingest_warehouse

# Output: Populates postgres with full transaction intelligence, rule evaluations, risk scores
```

### One-Shot: All Three Data Stages
```bash
# Run generate → seed → ingest in sequence (idempotent, safe to re-run)
docker compose exec backend bash -c \
  'python -m app.scripts.generate_enterprise_dataset && \
   python -m app.scripts.seed_fabric && \
   python -m app.scripts.ingest_warehouse'
```

### Verify Data Loaded
```bash
# Count transactions in Fabric (via gateway REST API)
curl http://localhost:3001/state/transaction-intelligence/ 2>/dev/null | jq 'length'

# Count records in Postgres warehouse
docker exec bti-postgres psql -U postgres -d bti -c \
  "SELECT 'raw.onchain_transactions' as table, count(*) FROM raw.onchain_transactions UNION ALL
   SELECT 'stage.transactions', count(*) FROM stage.transactions UNION ALL
   SELECT 'curated.transaction_intelligence', count(*) FROM curated.transaction_intelligence UNION ALL
   SELECT 'curated.rule_evaluations', count(*) FROM curated.rule_evaluations UNION ALL
   SELECT 'curated.customer_risk', count(*) FROM curated.customer_risk;"

# Show sample transactions in Fabric (raw JSON from chaincode state)
curl http://localhost:3001/state/transaction-intelligence/ | jq '.[] | {hash: .tx_hash, client_id, risk_level}' | head -20
```

---

## View Logs

### Logs for All Services
```bash
# Stream all service logs in real-time
docker compose logs -f

# Tail last 50 lines from all services
docker compose logs --tail=50

# Logs with timestamps
docker compose logs -f --timestamps
```

### Logs for Specific Services
```bash
# Backend FastAPI server
docker compose logs -f backend

# Postgres database
docker compose logs -f postgres

# Hyperledger Fabric network
docker compose logs -f fabric-network

# Fabric gateway
docker compose logs -f fabric-gateway

# Redis cache
docker compose logs -f redis

# Frontend
docker compose logs -f frontend
```

### Follow Logs for a Service Since a Time
```bash
# Logs from the last 10 minutes
docker compose logs -f --since 10m backend

# Logs from a specific time (RFC3339 format)
docker compose logs --since 2026-07-26T14:30:00Z backend
```

### Export Logs to File
```bash
# Save all service logs to a file
docker compose logs > docker-logs.txt

# Save backend logs
docker compose logs backend > backend-logs.txt

# Continuous export (streaming)
docker compose logs -f backend | tee backend-stream.log
```

---

## Executing Commands Inside Containers

### Backend (Python FastAPI)
```bash
# Interactive Python shell
docker compose exec backend python

# Run a Python script
docker compose exec backend python -m app.scripts.generate_enterprise_dataset

# Run a Bash command
docker compose exec backend bash -c 'ls -la app/scripts/'

# Check installed packages
docker compose exec backend pip list

# View environment variables
docker compose exec backend env | grep -E 'DATABASE_URL|REDIS_URL|AI_MODE'
```

### Postgres Database
```bash
# Interactive psql shell
docker compose exec postgres psql -U postgres -d bti

# Run a SQL query (non-interactive)
docker compose exec postgres psql -U postgres -d bti -c \
  "SELECT count(*) FROM curated.transaction_intelligence;"

# Backup database to SQL file
docker compose exec postgres pg_dump -U postgres -d bti > backup.sql

# Restore from SQL file
docker compose exec -T postgres psql -U postgres -d bti < backup.sql

# List all tables in warehouse
docker compose exec postgres psql -U postgres -d bti -c "\dt raw.* stage.* curated.* audit.*"

# Inspect table structure
docker compose exec postgres psql -U postgres -d bti -c "\d curated.transaction_intelligence"
```

### Redis Cache
```bash
# Interactive Redis CLI
docker compose exec redis redis-cli

# Check Redis key count
docker compose exec redis redis-cli DBSIZE

# Flush all cached data
docker compose exec redis redis-cli FLUSHALL

# Check specific key
docker compose exec redis redis-cli GET "narrative:0xseed001:compliance_officer"

# Monitor Redis commands in real-time
docker compose exec redis redis-cli MONITOR
```

### Hyperledger Fabric / Fabric Gateway
```bash
# List all keys in chaincode state (via gateway)
curl http://localhost:3001/state/transaction-intelligence/ | jq 'keys' | head -20

# Query one transaction from Fabric
curl http://localhost:3001/state/transaction-intelligence/0xseed001 | jq '.'

# Interactive shell in Fabric network (for peer commands)
docker compose exec fabric-network bash

# Inside Fabric container: query chaincode
docker compose exec fabric-network peer chaincode query \
  -C mychannel -n transaction-intelligence -c '{"function":"query","Args":["0xseed001"]}'

# Inside Fabric container: list installed chaincodes
docker compose exec fabric-network peer lifecycle chaincode queryinstalled
```

### Frontend (Node.js / Next.js)
```bash
# Interactive shell
docker compose exec frontend bash

# Check Node.js version
docker compose exec frontend node --version

# Run npm commands
docker compose exec frontend npm list

# Rebuild Next.js
docker compose exec frontend npm run build

# View environment
docker compose exec frontend env | grep NEXT_PUBLIC
```

---

## Rebuild & Restart

### Rebuild Images After Code Changes
```bash
# Rebuild all images (but don't restart containers)
docker compose build

# Rebuild a specific service
docker compose build backend

# Rebuild and restart (hard reset)
docker compose up -d --build backend

# Rebuild all services and restart everything
docker compose up -d --build
```

### Restart Services
```bash
# Restart one service (keeps container ID, re-runs entrypoint)
docker compose restart backend

# Restart all services
docker compose restart

# Stop a service and start it again (full container cycle)
docker compose stop backend && docker compose start backend

# Rebuild backend and restart with latest image
docker compose up -d --build --no-deps backend
```

---

## Cleanup & Maintenance

### Remove Unused Data
```bash
# Remove stopped containers
docker compose rm

# Remove containers and their volumes (data loss!)
docker compose down -v

# Prune all unused Docker images/containers/networks/volumes
docker system prune -a --volumes
```

### Inspect Running Containers
```bash
# Show resource usage (CPU, memory)
docker stats

# Show resource usage for specific container
docker stats bti-backend

# Inspect container config (detailed JSON)
docker inspect bti-postgres

# Show container processes
docker top bti-backend
```

### Copy Files To/From Containers
```bash
# Copy a file from container to host
docker cp bti-postgres:/var/lib/postgresql/data/postgresql.conf ./postgresql.conf

# Copy a file from host to container
docker cp ./sample.json bti-backend:/app/sample.json

# Copy an entire directory
docker cp bti-postgres:/var/lib/postgresql/data ./postgres-backup
```

---

## Common Troubleshooting

### Service Failed to Start
```bash
# Check full logs for the failed service
docker compose logs -f backend

# Restart the service
docker compose restart backend

# Nuclear option: remove and rebuild
docker compose down && docker compose up -d --build
```

### Port Already in Use
```bash
# Find process using port 8000
lsof -i :8000

# Kill the process (macOS/Linux)
kill -9 <PID>

# On Windows PowerShell
Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue | \
  Select-Object -ExpandProperty OwningProcess | \
  ForEach-Object { Stop-Process -Id $_ -Force }
```

### Database Connection Issues
```bash
# Test database connectivity
docker compose exec backend python -c \
  "import psycopg2; conn = psycopg2.connect('postgresql://postgres:postgres@postgres:5432/bti'); print('✓ Connected')"

# Check database size
docker compose exec postgres psql -U postgres -d bti -c "SELECT pg_size_pretty(pg_database_size('bti'));"
```

### Fabric Chaincode Issues
```bash
# Check if chaincode is installed
docker compose exec fabric-network peer lifecycle chaincode queryinstalled

# Check if chaincode is committed (approved on channel)
docker compose exec fabric-network peer lifecycle chaincode querycommitted -C mychannel

# Reset Fabric (WARNING: deletes all on-chain data)
docker compose down -v && docker compose up -d fabric-network
```

### Data Not Loading
```bash
# Verify sample data was generated
docker compose exec backend ls -lah sample_data/scenarios/

# Check if Fabric is healthy before seeding
curl http://localhost:3001/ || echo "Gateway not ready"

# Verify database tables exist
docker compose exec postgres psql -U postgres -d bti -c "\dt raw.* stage.*"

# Tail logs during ingest to catch errors
docker compose logs -f backend &
docker compose exec backend python -m app.scripts.ingest_warehouse
```

---

## Performance & Monitoring

### Monitor in Real-Time
```bash
# Watch container stats (updates every 2 seconds)
watch -n 2 'docker stats --no-stream'

# Follow backend requests
docker compose logs -f backend | grep -E 'POST|GET|PUT|DELETE|ERROR'

# Monitor Redis memory
docker compose exec redis redis-cli INFO memory

# Check Postgres slow queries
docker compose exec postgres psql -U postgres -d bti -c \
  "SELECT query, calls, mean_exec_time FROM pg_stat_statements ORDER BY mean_exec_time DESC LIMIT 10;"
```

### Inspect Network
```bash
# Show all Docker networks
docker network ls

# Inspect compose network (service-to-service DNS)
docker network inspect blockbusters-lbg-hack2026_default

# Test network connectivity between services
docker compose exec backend ping postgres
docker compose exec backend curl http://fabric-gateway:3001/
```

---

## Key Service Endpoints (Internal & External)

| Service | Container Name | Internal | External | Purpose |
|---------|---|---|---|---|
| **Fabric Network** | bti-fabric-network | fabric-network:8080 | localhost:8080 | Microfab REST API for Fabric operations |
| **Fabric Gateway** | bti-fabric-gateway | fabric-gateway:3001 | localhost:3001 | HTTP facade over Fabric Gateway SDK |
| **Postgres** | bti-postgres | postgres:5432 | localhost:5432 | Data warehouse (raw/stage/curated/audit) |
| **Redis** | bti-redis | redis:6379 | localhost:6379 | Narrative caching + session store |
| **Backend** | bti-backend | backend:8000 | localhost:8000 | FastAPI server; Swagger UI at `/docs` |
| **Frontend** | bti-frontend | frontend:3000 | localhost:3000 | Next.js UI |
| **Docs Site** | (local) | — | localhost:4173 | Static HTML docs (run: `cd docs-site && python -m http.server 4173`) |

---

## Typical Workflow

### 1. Development Loop
```bash
# Start all services once
docker compose up -d

# Make code changes locally (backend, frontend)

# Rebuild and restart changed services
docker compose up -d --build backend frontend

# Check logs for errors
docker compose logs -f backend
```

### 2. Load & Test Data
```bash
# Generate and load all sample data
docker compose exec backend bash -c \
  'python -m app.scripts.generate_enterprise_dataset && \
   python -m app.scripts.seed_fabric && \
   python -m app.scripts.ingest_warehouse'

# Verify data loaded
curl http://localhost:8000/api/health
curl http://localhost:8000/api/anomalies

# Test frontend
open http://localhost:3000
```

### 3. Inspection & Debugging
```bash
# Backend logs
docker compose logs -f backend

# Database query
docker compose exec postgres psql -U postgres -d bti -c \
  "SELECT client_id, count(*) FROM curated.transaction_intelligence GROUP BY client_id;"

# Check Fabric state
curl http://localhost:3001/state/transaction-intelligence/ | jq '.[0:5]'
```

### 4. Clean & Restart
```bash
# Full reset (deletes all volumes/data)
docker compose down -v && docker compose up -d --build

# Reload data
docker compose exec backend bash -c \
  'python -m app.scripts.generate_enterprise_dataset && \
   python -m app.scripts.seed_fabric && \
   python -m app.scripts.ingest_warehouse'
```

---

## Additional Resources

- **docker-compose.yml**: Service definitions, volumes, health checks, environment variables
- **backend/Dockerfile**: Python FastAPI container build
- **frontend/Dockerfile**: Node.js/Next.js container build
- **infrastructure/fabric/gateway/Dockerfile**: Fabric Gateway REST service
- **SETUP.md**: Step-by-step setup and first-run instructions
- **docker compose help**: `docker compose --help` or `docker compose COMMAND --help`

