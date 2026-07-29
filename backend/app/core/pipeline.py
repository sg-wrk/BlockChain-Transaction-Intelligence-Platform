from datetime import datetime, timezone
from typing import Any, Dict
import logging
from time import perf_counter

from fastapi import HTTPException

from app.core import warehouse_repo
from app.core.contextual_rule_pipeline import ContextualRulePipeline
from app.core.fabric_adapter import (
    FabricAdapter,
    FabricTransactionNotFoundError,
    FabricUnavailableError,
)
from app.core.decoder import decode_transaction
from app.core.enricher import Enricher
from app.core.history_builder_engine import build_history_context_from_records, build_merged_transaction_history
from app.core.investigation_context import InvestigationContext
from app.core.investigation_context_builder import InvestigationContextBuilder
from app.core.persistence import persist_transaction
from app.core.recommendation_engine import RecommendationEngine
from app.core.rule_engine import RuleEngine


class IntelligencePipeline:
    def __init__(self, adapter: FabricAdapter, enricher: Enricher, rule_engine: RuleEngine | None = None) -> None:
        self.adapter = adapter
        self.enricher = enricher
        self.rule_engine = rule_engine or RuleEngine()
        self.contextual_pipeline = ContextualRulePipeline(self.rule_engine)
        # Session cache of transaction hashes already confirmed on the Fabric
        # ledger during this process. Lets a repeat lookup skip the gateway
        # round-trip (the "already searched this session" exception) while
        # Fabric stays authoritative for first-time lookups.
        self._verified_hashes: set[str] = set()

    def build(
        self,
        query_hash: str,
        date_from: str | None = None,
        date_to: str | None = None,
        history_days: int = 30,
    ) -> InvestigationContext:
        logger = logging.getLogger("uvicorn.error")
        total_start = perf_counter()
        logger.info("pipeline.build start query_hash=%s history_days=%s", query_hash, history_days)

        # Lookup reads the ingested warehouse first (Postgres), falling back to
        # the seed files. We only touch the chain to backfill a missing payload.
        lookup_start = perf_counter()
        resolved = warehouse_repo.resolve_transaction(query_hash)
        logger.info("pipeline.build lookup_done query_hash=%s elapsed=%.3fs", query_hash, perf_counter() - lookup_start)
        if not resolved:
            raise HTTPException(status_code=404, detail="Transaction hash not found in warehouse or scenario mapping")

        scenario, lookup_context, onchain_payload = resolved

        # Determine blockchain verification against the Hyperledger Fabric
        # ledger. When the toggle is ON, Fabric is authoritative: the
        # transaction must be confirmed on-chain (or already verified this
        # session) - there is no silent seed fallback. When OFF, we run in seed
        # mode and never claim blockchain verification.
        blockchain_verified = False
        blockchain_source = "seed"
        chain_id = (
            lookup_context.get("scenario_hash")
            or lookup_context.get("onchain_hash")
            or query_hash
        )

        if self.adapter.enabled:
            if query_hash in self._verified_hashes:
                # Already confirmed on-chain earlier in this session - the
                # explicit cache exception, so we skip the gateway round-trip.
                blockchain_verified = True
                blockchain_source = "hyperledger_fabric_cache"
                logger.info("pipeline.build fabric_cache_hit query_hash=%s", query_hash)
            else:
                try:
                    fetched = self.adapter.fetch_onchain_strict(chain_id)
                except FabricUnavailableError as exc:
                    logger.error("pipeline.build fabric_unavailable query_hash=%s error=%s", query_hash, exc)
                    raise HTTPException(
                        status_code=503,
                        detail=(
                            "Hyperledger Fabric is enabled but the ledger gateway is "
                            f"unreachable ({exc}). Start the Fabric network/gateway, or "
                            "disable the Hyperledger toggle to use seed data."
                        ),
                    ) from exc
                except FabricTransactionNotFoundError as exc:
                    logger.warning("pipeline.build fabric_not_found query_hash=%s chain_id=%s", query_hash, chain_id)
                    raise HTTPException(
                        status_code=404,
                        detail=(
                            f"Transaction {query_hash} was not found on the Hyperledger "
                            "Fabric ledger. Seed fallback is disabled while the "
                            "Hyperledger toggle is enabled."
                        ),
                    ) from exc
                if fetched:
                    onchain_payload = fetched
                blockchain_verified = True
                blockchain_source = "hyperledger_fabric"
                self._verified_hashes.add(query_hash)
        else:
            # Seed mode: best-effort chain backfill only, never verified.
            if not onchain_payload and lookup_context.get("onchain_hash"):
                onchain_payload = self.adapter.fetch_onchain(lookup_context.get("onchain_hash") or "")

        decode_start = perf_counter()
        decoded = decode_transaction(scenario, lookup_context, onchain_payload)
        logger.info("pipeline.build decode_done query_hash=%s elapsed=%.3fs", query_hash, perf_counter() - decode_start)

        enrich_start = perf_counter()
        enriched = self.enricher.enrich(decoded)
        logger.info("pipeline.build enrich_done query_hash=%s elapsed=%.3fs", query_hash, perf_counter() - enrich_start)
        client = enriched.get("client", {})

        base_rules_start = perf_counter()
        base_rules, base_trace = self.rule_engine.evaluate_base_rules_with_trace(decoded, client)
        base_risk = self.rule_engine.calculate_risk(base_rules)
        logger.info("pipeline.build base_rules_done query_hash=%s elapsed=%.3fs risk_score=%s", query_hash, perf_counter() - base_rules_start, base_risk.get("risk_score"))

        pattern_needs_history = decoded.get("pattern") in {"cycling", "recon_break"} or bool(decoded.get("duplicate_po", False))
        should_run_history_check = pattern_needs_history or base_risk["risk_score"] >= 40

        history_context: Dict[str, Any] = {
            "history_found": False,
            "window_days": max(history_days, 1),
            "source": "skipped",
        }
        merged_records = []
        contextual_rules = []
        contextual_trace = []
        timeline_updates = []

        # Always retrieve the customer's transaction history so the Transactions
        # tab, timeline, and customer-risk profile reflect the customer's real
        # activity for the selected date window - independent of the current
        # transaction's risk. Only the heavier contextual RULE evaluation below
        # stays gated on `should_run_history_check` for performance.
        history_start = perf_counter()
        investigation_ts = datetime.now(timezone.utc)
        merged_records = build_merged_transaction_history(
            customer_id=decoded.get("client_id", ""),
            current_tx=decoded,
            investigation_timestamp=investigation_ts,
            date_from=date_from,
            date_to=date_to,
            history_days=max(history_days, 1),
        )

        # Convert to legacy history_context format for RuleEngine compatibility
        history_context = build_history_context_from_records(
            records=merged_records,
            current_tx=decoded,
            client=client,
            history_days=max(history_days, 1),
        )
        logger.info(
            "pipeline.build history_done query_hash=%s elapsed=%.3fs merged_records=%s",
            query_hash,
            perf_counter() - history_start,
            len(merged_records),
        )

        # Run contextual rules via ContextualRulePipeline
        contextual_start = perf_counter()
        contextual_result = self.contextual_pipeline.execute(
            decoded=decoded,
            history_context=history_context,
            history_check_applied=should_run_history_check,
        )
        logger.info("pipeline.build contextual_done query_hash=%s elapsed=%.3fs triggered=%s", query_hash, perf_counter() - contextual_start, len(contextual_result.triggered_rules))
        contextual_rules = contextual_result.triggered_rules
        contextual_trace = contextual_result.rule_execution_trace
        timeline_updates = [item.model_dump() for item in contextual_result.timeline_updates]

        rules = [*base_rules, *contextual_rules]
        rule_execution_trace = [*base_trace, *contextual_trace]
        reconciliation = self.rule_engine.evaluate_reconciliation(enriched.get("ledger_context", {}))

        lookup_hash = decoded.get("hash") or query_hash

        # Build unified investigation context with four independent risk scores
        context_build_start = perf_counter()
        investigation = InvestigationContextBuilder.build(
            lookup_hash=lookup_hash,
            decoded=decoded,
            enriched=enriched,
            triggered_rules=rules,
            base_triggered_rules=base_rules,
            contextual_triggered_rules=contextual_rules,
            rule_execution_trace=rule_execution_trace,
            history_context=history_context,
            history_check_applied=should_run_history_check,
            history_records=[
                record.model_dump()
                for record in merged_records
                if record.source != "current"
            ],
            timeline_updates=timeline_updates,
            reconciliation=reconciliation,
            rule_engine=self.rule_engine,
        )
        logger.info("pipeline.build context_model_done query_hash=%s elapsed=%.3fs", query_hash, perf_counter() - context_build_start)

        # Surface the Hyperledger Fabric verification result on the context so
        # the API/UI report an honest on-chain status (never a hardcoded flag).
        investigation.blockchain_verified = blockchain_verified
        investigation.blockchain_source = blockchain_source

        # Generate deterministic recommendations based on triggered rules and risk
        recommendation_start = perf_counter()
        recommendations = RecommendationEngine.generate_recommendations(
            triggered_rules=rules,
            risk_level=investigation.overall_investigation_risk.get("level", investigation.transaction_risk.level),
            transaction_risk_score=investigation.overall_investigation_risk.get("score", investigation.transaction_risk.score),
        )
        investigation.recommendations = recommendations
        logger.info("pipeline.build recommendations_done query_hash=%s elapsed=%.3fs", query_hash, perf_counter() - recommendation_start)

        # Persist using legacy format for now
        persist_start = perf_counter()
        legacy_payload = investigation.to_dict_legacy()
        persist_transaction(lookup_hash, legacy_payload)
        logger.info("pipeline.build persist_done query_hash=%s elapsed=%.3fs", query_hash, perf_counter() - persist_start)
        logger.info("pipeline.build end query_hash=%s total_elapsed=%.3fs", query_hash, perf_counter() - total_start)

        return investigation
