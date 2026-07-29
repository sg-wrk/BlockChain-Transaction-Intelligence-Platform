# Testing and Acceptance Criteria

## Unit Tests
- Rule engine tests for all 8 rules.
- Risk threshold classification tests.
- Narrative guardrail validation tests.

## Integration Tests
- Hash lookup pipeline: fetch -> decode -> enrich -> detect -> narrate.
- Cache behavior for repeated narrative requests.
- Anomaly list endpoint returns expected seeded records.

## Operational Verification Scripts
- `infrastructure/scripts/smoke-test.ps1`
	- validates Docker, backend health, lookup, narrative cache, anomalies, report, and frontend reachability.
- `infrastructure/scripts/restart-check.ps1`
	- restarts backend service and verifies recovery with health and lookup checks.

## Acceptance Gates
1. All tests pass.
2. Clean startup and reseed succeeds on a fresh machine.
3. End-to-end lookup for seeded hash completes under 5 seconds (typical local run).
4. Fallback mode works without internet or API key.
5. Smoke test script passes.
6. Restart check script passes.
