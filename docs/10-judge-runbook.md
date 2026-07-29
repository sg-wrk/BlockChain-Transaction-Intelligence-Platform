# Judge Runbook

## Purpose
This runbook is for judges and reviewers to execute a complete walkthrough in under 10 minutes.

## Setup
1. Start Docker Desktop.
2. Run `docker compose up -d --build`.
3. Run `powershell -ExecutionPolicy Bypass -File infrastructure/scripts/seed-demo.ps1`.
4. Open frontend at `http://localhost:3000`.

## Demo Journey
1. Load `0xseed002` (critical off-hours near full-balance withdrawal).
2. Confirm risk score and triggered rules.
3. Generate narrative for Compliance Officer.
4. Switch audience to Internal Auditor and regenerate.
5. Show anomalies list.
6. Export audience-aware client report PDF.

## What To Validate
- Deterministic rules are stable and explainable.
- Narrative changes by audience while facts remain the same.
- Generated results are reproducible across restarts.

## Reliability Commands
- Smoke test: `powershell -ExecutionPolicy Bypass -File infrastructure/scripts/smoke-test.ps1`
- Restart check: `powershell -ExecutionPolicy Bypass -File infrastructure/scripts/restart-check.ps1`
