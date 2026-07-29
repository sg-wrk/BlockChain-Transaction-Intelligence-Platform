Write-Host "Seeding deterministic on-chain demo data..."

docker compose exec backend python -m app.scripts.seed_fabric
if ($LASTEXITCODE -ne 0) {
	throw "Seed failed. Ensure docker compose services are running and the Fabric gateway is connected (GET http://localhost:3001/health)."
}

Write-Host "Seeding finished. Generated mappings written to sample_data/generated/scenario_hashes.json"
