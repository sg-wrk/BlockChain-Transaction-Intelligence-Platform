"""Route-oriented application services.

This module is the composition boundary between FastAPI and the core domain
components.  Keeping this orchestration here makes routes transport-only and
allows the behavior to be exercised without an HTTP client.
"""

from typing import Any, Callable, Dict, List

import asyncio

from app.config import settings
from app.core import db
from app.core.audience_profiles import (
    filter_investigation_for_audience,
    get_audience_profile,
    list_audience_profiles,
    normalize_audience,
)
from app.core.fabric_adapter import FabricAdapter
from app.core.narrator import generate_aggregate_narrative
from app.core.reports import (
    aggregate_faults,
    build_report_pdf,
    combined_overall_risk,
    fetch_deduped_records,
)
from app.core.warehouse import fetch_reporting_records, write_insight_record
from app.services.intelligence import IntelligenceService
from app.services.narrative import NarrativeService


# Preset date ranges exposed by the Transactions-tab AI narrative button.
_RANGE_DAYS: Dict[str, int] = {
    "today": 1,
    "last_7": 7,
    "last_30": 30,
    "last_90": 90,
}


class ApplicationService:
    """Coordinates use cases exposed by the HTTP API."""

    def __init__(
        self,
        intelligence: IntelligenceService,
        narratives: NarrativeService,
        adapter: FabricAdapter,
        ingest_warehouse: Callable[[], Dict[str, Any]],
    ) -> None:
        self._intelligence = intelligence
        self._narratives = narratives
        self._adapter = adapter
        self._ingest_warehouse = ingest_warehouse

    def health(self, migrations: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "status": "ok",
            "phase": "phase_5_pipeline",
            "warehouse": "postgres" if db.is_enabled() else "local_jsonl",
            "migrations": migrations,
        }

    def ingest(self) -> Dict[str, Any]:
        return self._ingest_warehouse()

    def transaction(self, tx_hash: str) -> Dict[str, Any]:
        return self._intelligence.get_transaction(tx_hash)

    async def narrative(self, tx_hash: str, audience: str) -> Dict[str, Any]:
        audience_key = normalize_audience(audience)
        context = self._intelligence.get_transaction_context(tx_hash)
        intelligence = context.to_dict_legacy()
        narrative, cached = await self._narratives.get_or_create(tx_hash, audience_key, context)
        return {
            "tx_hash": tx_hash,
            "audience": audience_key,
            "audience_profile": get_audience_profile(audience_key),
            "risk_level": intelligence["risk_level"],
            "risk_score": intelligence["risk_score"],
            "narrative": narrative,
            "cached": cached,
            "ai_config": settings.get_ai_config(),
        }

    async def investigation(
        self,
        tx_hash: str,
        audience: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
        history_days: int = 30,
    ) -> Dict[str, Any]:
        """Get complete investigation context with optional narrative.
        
        Returns the full InvestigationContext as a dict suitable for API responses.
        Optionally includes AI narrative if audience is specified.
        """
        context = self._intelligence.get_transaction_context(
            tx_hash,
            date_from=date_from,
            date_to=date_to,
            history_days=history_days,
        )
        audience_key = normalize_audience(audience)

        investigation_dict = context.to_dict_for_api()
        investigation_view = filter_investigation_for_audience(investigation_dict, audience_key)
        
        # Optionally include AI narrative if audience specified
        narrative = None
        cached = False
        if audience is not None:
            narrative, cached = await self._narratives.get_or_create(tx_hash, audience_key, context)
        
        # Write investigation record
        warehouse_status = write_insight_record(context.to_dict_legacy())
        
        return {
            "audience": audience_key,
            "audience_profile": get_audience_profile(audience_key),
            "available_audiences": list_audience_profiles(),
            "investigation": investigation_view,
            "narrative": narrative,
            "cached": cached,
            "warehouse": warehouse_status,
            "ai_config": settings.get_ai_config(),
        }

    def anomalies(self) -> Dict[str, List[Dict[str, Any]]]:
        """Fetch anomalies (risk_score >= 40) from persisted runtime records.
        
        Performance: O(n) read from runtime_records.json instead of O(n*full_pipeline).
        Anomalies are deterministic from seeded scenarios and already cached after
        each investigation. If a scenario hasn't been investigated yet, it's skipped.
        
        This avoids rerunning the full rule-engine pipeline for every scenario on
        every page load.
        """
        items: List[Dict[str, Any]] = []
        
        # Read anomalies from persisted runtime records (BE-P1 optimization)
        runtime_records = self._read_runtime_anomalies()
        for hash_key, payload in runtime_records.items():
            if payload.get("risk_score", 0) >= 40:
                decoded = payload.get("decoded", {})
                items.append(
                    {
                        "hash": hash_key,
                        "scenario_hash": decoded.get("scenario_hash"),
                        "summary": payload.get("summary", ""),
                        "risk_score": payload.get("risk_score", 0),
                        "risk_level": payload.get("risk_level", "Record Only"),
                    }
                )
        
        # Sort by risk_score descending
        items.sort(key=lambda x: x["risk_score"], reverse=True)
        
        return {"items": items}

    def audience_profiles(self) -> Dict[str, Any]:
        profiles = list_audience_profiles()
        return {
            "default_audience": "compliance_officer",
            "audiences": profiles,
        }
    
    def _read_runtime_anomalies(self) -> Dict[str, Any]:
        """Read persisted investigation records (runtime cache).
        
        Returns dict of {lookup_hash: investigation_payload}.
        Falls back to empty dict if file doesn't exist.
        """
        from pathlib import Path
        root = next(
            (p for p in Path(__file__).resolve().parents if (p / "sample_data").is_dir()),
            Path(__file__).resolve().parents[3],
        )
        runtime_file = root / "sample_data" / "generated" / "runtime_records.json"
        
        if not runtime_file.exists():
            return {}
        
        try:
            import json
            with runtime_file.open("r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("transactions", {})
        except Exception:
            return {}

    def report(self, client_id: str, days: int, audience: str | None = None) -> Dict[str, Any]:
        audience_key = normalize_audience(audience)
        profile = get_audience_profile(audience_key)
        records = fetch_reporting_records(client_id, days)

        if audience_key == "relationship_manager":
            records = [
                {
                    "tx_hash": item.get("tx_hash"),
                    "transaction_id": item.get("transaction_id"),
                    "client_id": item.get("client_id"),
                    "event_time": item.get("event_time"),
                    "risk_level": item.get("risk_level"),
                    "summary": item.get("summary"),
                }
                for item in records
            ]

        return {
            "client_id": client_id,
            "audience": audience_key,
            "audience_profile": profile,
            "report_template": profile.get("report_template", {}),
            "days": days,
            "warehouse_mode": "postgres" if db.is_enabled() else "local_jsonl",
            "record_count": len(records),
            "records": records,
        }

    def report_pdf(self, client_id: str, days: int, audience: str | None = None) -> bytes:
        audience_key = normalize_audience(audience)
        records = fetch_deduped_records(client_id, days)

        # The Gemini AI regulatory narrative is only added to the FCA examiner
        # 30-day report, and only when AI is actually on. It never replaces the
        # deterministic findings — it interprets them.
        ai_narrative = None
        if audience_key == "fca_examiner" and settings.ai_mode == "gemini_flash" and settings.gemini_api_key:
            combined = combined_overall_risk(records)
            faults = aggregate_faults(records)
            ai_narrative = asyncio.run(
                generate_aggregate_narrative(
                    ai_mode=settings.ai_mode,
                    gemini_api_key=settings.gemini_api_key,
                    audience=audience_key,
                    client_id=client_id,
                    scope_label=f"{days}-day regulatory audit report",
                    combined_risk=combined,
                    faults=faults,
                    records=records,
                    model=settings.ai_model,
                )
            )
            if ai_narrative:
                ai_narrative.setdefault("model", settings.ai_model)

        return build_report_pdf(
            client_id,
            days,
            audience=audience_key,
            records=records,
            ai_narrative=ai_narrative,
        )

    async def customer_period_narrative(
        self,
        client_id: str,
        range_key: str,
        audience: str | None = None,
    ) -> Dict[str, Any]:
        """Gemini-only customer behaviour narrative for a preset date range.

        Returns the combined Overall Investigation Risk for the range plus, when
        AI is on, an audience-specific narrative about the customer's conduct and
        behaviour. When AI is off the narrative is null and ``ai_enabled`` is
        False (the button is a no-op in that state).
        """
        audience_key = normalize_audience(audience)
        days = _RANGE_DAYS.get(range_key, 30)
        records = fetch_deduped_records(client_id, days)
        combined = combined_overall_risk(records)
        faults = aggregate_faults(records)

        narrative = await generate_aggregate_narrative(
            ai_mode=settings.ai_mode,
            gemini_api_key=settings.gemini_api_key,
            audience=audience_key,
            client_id=client_id,
            scope_label=f"customer behaviour review ({range_key.replace('_', ' ')}, {days} days)",
            combined_risk=combined,
            faults=faults,
            records=records,
            model=settings.ai_model,
        )

        return {
            "client_id": client_id,
            "audience": audience_key,
            "range": range_key,
            "days": days,
            "ai_enabled": settings.ai_mode == "gemini_flash" and bool(settings.gemini_api_key),
            "record_count": combined.get("record_count", 0),
            "combined_risk": combined,
            "top_faults": faults[:8],
            "narrative": narrative,
        }
