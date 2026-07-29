# Handoff Checklist

## Environment
- Docker Desktop installed and running.
- Node.js and npm installed.
- Python available for local utility checks.

## Startup
- `.env` created from `.env.example`.
- `docker compose up -d --build` completed.
- `seed-demo.ps1` executed.

## Functional Checks
- Frontend loads at `http://localhost:3000`.
- Backend health returns `ok`.
- Lookup works for seeded scenarios.
- Narrative generation works and cache toggles to `cached=true` on second call.
- Anomalies endpoint returns data.
- Report endpoint returns records.

## Reliability Checks
- `smoke-test.ps1` passes.
- `restart-check.ps1` passes.

## Demo Assets Ready
- Judge runbook reviewed.
- Five-minute script rehearsed.
- Architecture one-pager reviewed.
- Fallback path explained if Docker or Gemini API is not ready (template narrative mode).
