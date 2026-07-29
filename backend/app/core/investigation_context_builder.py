"""
InvestigationContextBuilder: Factory for constructing InvestigationContext
from pipeline intermediate results.

This builder encapsulates the logic of assembling all investigation data
into the unified domain model with four independent risk scores.
"""

from datetime import UTC, datetime
from typing import Any, Dict, List, Optional

from app.core.investigation_context import (
    BehaviourRiskAssessment,
    CustomerDetails,
    EvidenceItem,
    HistoricalTransactions,
    InvestigationContext,
    Reconciliation,
    RiskAssessment,
    RiskBreakdown,
    RuleExecutionTrace,
    RuleResult,
    TimelineEntry,
    TransactionDetails,
)
from app.core.rule_engine import RuleEngine


class InvestigationContextBuilder:
    """Builds an InvestigationContext from pipeline components with four independent risk scores."""

    @staticmethod
    def _build_timeline(
        *,
        decoded: Dict[str, Any],
        history_records: List[Dict[str, Any]],
        triggered_rules: List[Dict[str, Any]],
        contextual_updates: List[Dict[str, Any]],
        investigation_created_at: str,
    ) -> List[TimelineEntry]:
        events: List[TimelineEntry] = []

        for record in history_records:
            source = record.get("source", "unknown")
            if source == "warehouse_history":
                event_name = "historical_event"
            elif source == "same_day":
                event_name = "today_event"
            else:
                event_name = "history_event"

            events.append(
                TimelineEntry(
                    event=event_name,
                    timestamp=record.get("datetime"),
                    details={
                        "hash": record.get("hash"),
                        "amount": record.get("amount"),
                        "pattern": record.get("pattern"),
                        "source": source,
                    },
                )
            )

        events.append(
            TimelineEntry(
                event="current_transaction",
                timestamp=decoded.get("datetime"),
                details={
                    "hash": decoded.get("hash") or decoded.get("transaction_id"),
                    "amount": decoded.get("amount"),
                    "pattern": decoded.get("pattern"),
                    "duplicate_po": decoded.get("duplicate_po", False),
                },
            )
        )

        for rule in triggered_rules:
            events.append(
                TimelineEntry(
                    event="triggered_rule",
                    timestamp=decoded.get("datetime"),
                    details={
                        "code": rule.get("code"),
                        "name": rule.get("name"),
                        "severity": rule.get("severity"),
                        "score": rule.get("score"),
                    },
                )
            )

        events.append(
            TimelineEntry(
                event="investigation_created",
                timestamp=investigation_created_at,
                details={"status": "created"},
            )
        )

        for update in contextual_updates:
            events.append(
                TimelineEntry(
                    event=update.get("event", "contextual_rules"),
                    timestamp=update.get("timestamp"),
                    details=update.get("details", {}),
                )
            )

        events.append(
            TimelineEntry(
                event="narrative_generated",
                timestamp=None,
                details={"status": "pending"},
            )
        )

        def _sort_key(item: TimelineEntry) -> tuple[int, str]:
            ts = item.timestamp or ""
            # Keep events with missing timestamps at the end.
            return (1 if not ts else 0, ts)

        return sorted(events, key=_sort_key)

    @staticmethod
    def build(
        lookup_hash: str,
        decoded: Dict[str, Any],
        enriched: Dict[str, Any],
        triggered_rules: List[Dict[str, Any]],
        base_triggered_rules: List[Dict[str, Any]],
        contextual_triggered_rules: List[Dict[str, Any]],
        rule_execution_trace: List[Dict[str, Any]],
        history_context: Dict[str, Any],
        history_check_applied: bool,
        history_records: Optional[List[Dict[str, Any]]] = None,
        timeline_updates: Optional[List[Dict[str, Any]]] = None,
        reconciliation: Optional[Dict[str, Any]] = None,
        rule_engine: Optional[RuleEngine] = None,
    ) -> InvestigationContext:
        """Assemble all pipeline results into a unified InvestigationContext with four independent risk scores.
        
        Args:
            lookup_hash: Transaction hash being investigated
            decoded: Decoded transaction data
            enriched: Enriched transaction data with client profile
            triggered_rules: All triggered rules (base + contextual)
            base_triggered_rules: Base rules that triggered
            contextual_triggered_rules: Contextual rules that triggered
            rule_execution_trace: Execution trace for all rules
            history_context: Historical transaction context
            history_check_applied: Whether history check was performed
            reconciliation: Ledger reconciliation result
            rule_engine: RuleEngine instance for computing risk scores (optional)
        """
        
        # Initialize rule engine if not provided
        if rule_engine is None:
            rule_engine = RuleEngine()

        # Extract customer details
        client = enriched.get("client", {})
        customer = CustomerDetails(
            client_id=client.get("client_id") or decoded.get("client_id") or "unknown",
            name=client.get("name"),
            wallet_address=client.get("wallet_address"),
            expected_window_start=client.get("expected_window_start"),
            expected_window_end=client.get("expected_window_end"),
            balance=client.get("balance"),
            daily_limit=client.get("daily_limit"),
            kyc_status=client.get("kyc_status"),
            risk_tier=client.get("risk_tier"),
            segment=client.get("segment"),
            relationship_manager=client.get("relationship_manager"),
            token=client.get("token"),
            expected_behaviour=client.get("expected_behaviour"),
        )

        # Build transaction details
        transaction = TransactionDetails(
            hash=lookup_hash,
            transaction_id=decoded.get("transaction_id"),
            scenario_hash=decoded.get("scenario_hash"),
            client_id=decoded.get("client_id"),
            amount=decoded.get("amount"),
            datetime=decoded.get("datetime"),
            hour=decoded.get("hour"),
            summary=decoded.get("summary", "No summary available"),
            pattern=decoded.get("pattern"),
            duplicate_po=decoded.get("duplicate_po", False),
            oracle_status=decoded.get("oracle_status"),
            mint_status=decoded.get("mint_status"),
            method=decoded.get("method") or decoded.get("function"),
            method_id=decoded.get("method_id"),
            method_signature=decoded.get("method_signature"),
            decoded_params=decoded.get("decoded_params"),
            wallet=decoded.get("wallet") or decoded.get("from"),
            to_address=decoded.get("to"),
            counterparty=decoded.get("counterparty"),
            token=decoded.get("token"),
            network=decoded.get("network"),
            block_number=decoded.get("block_number"),
            block_timestamp=decoded.get("block_timestamp"),
            settlement_reference=decoded.get("settlement_reference"),
            onchain_data=decoded.get("onchain"),
        )

        # FOUR INDEPENDENT RISK SCORES
        # 1. Transaction Risk: Based on all rules triggered for this
        # investigation (base + contextual), because each triggered rule was
        # evaluated in the context of the current transaction under review.
        transaction_rules = [*base_triggered_rules, *contextual_triggered_rules]
        transaction_risk_dict = rule_engine.calculate_transaction_risk(transaction_rules)
        transaction_risk = RiskAssessment(
            score=transaction_risk_dict.get("score", 0),
            level=transaction_risk_dict.get("level", "Record Only"),
            raw_score=transaction_risk_dict.get("raw_score"),
            capped=transaction_risk_dict.get("capped_at_100", False),
            contributors=transaction_risk_dict.get("contributors", []),
            explanation=transaction_risk_dict.get("explanation", ""),
        )

        # 2. Behaviour Risk: Based on contextual rules only (customer patterns from merged history)
        behaviour_risk_dict = rule_engine.calculate_behaviour_risk(
            contextual_triggered_rules, history_context
        )
        behaviour_risk = RiskAssessment(
            score=behaviour_risk_dict.get("score", 0),
            level=behaviour_risk_dict.get("level", "Record Only"),
            raw_score=behaviour_risk_dict.get("raw_score"),
            capped=behaviour_risk_dict.get("capped_at_100", False),
            contributors=behaviour_risk_dict.get("contributors", []),
            explanation=behaviour_risk_dict.get("explanation", ""),
        )

        # 3. Customer Risk: Based on customer profile (existing implementation)
        customer_risk_dict = rule_engine.calculate_customer_risk(history_context)
        customer_risk_obj = BehaviourRiskAssessment(
            score=customer_risk_dict.get("score", 0),
            level=customer_risk_dict.get("level", "Record Only"),
            raw_score=customer_risk_dict.get("raw_score"),
            capped=customer_risk_dict.get("capped_at_100", False),
            contributors=customer_risk_dict.get("contributors", []),
            factors=customer_risk_dict.get("factors"),
            explanation=customer_risk_dict.get("explanation", ""),
        )

        # 4. Overall Investigation Risk: Weighted combination of three risks
        overall_investigation_risk = rule_engine.calculate_overall_investigation_risk(
            transaction_risk_dict,
            behaviour_risk_dict,
            customer_risk_dict,
        )

        # Build historical transactions context
        historical = HistoricalTransactions(
            history_found=history_context.get("history_found", False),
            window_days=history_context.get("window_days", 30),
            window_start=history_context.get("window_start"),
            window_end=history_context.get("window_end"),
            tx_count=history_context.get("tx_count_window", 0),
            cycling_count=history_context.get("cycling_count_window", 0),
            recon_break_count=history_context.get("recon_break_count_window", 0),
            duplicate_po_count=history_context.get("duplicate_po_count_window", 0),
            off_hours_ratio=history_context.get("off_hours_ratio_window", 0.0),
            prior_alerts_count=history_context.get("prior_alerts_window", 0),
            source=history_context.get("source", "unknown"),
        )

        # Build rule results with evidence
        rule_results = []
        evidence_items = []
        for rule in triggered_rules:
            rule_results.append(
                RuleResult(
                    code=rule.get("code", "R-??"),
                    name=rule.get("name", "Unnamed rule"),
                    description=rule.get("description", ""),
                    triggered=True,
                    stage=rule.get("source", "base") == "history_window" and "contextual" or "base",
                    severity=rule.get("severity", "UNKNOWN"),
                    score=rule.get("score", 0),
                    evidence=rule.get("evidence"),
                )
            )
            # Extract evidence items
            rule_evidence = rule.get("evidence", {}) or {}
            for field, value in rule_evidence.items():
                evidence_items.append(
                    EvidenceItem(
                        rule_code=rule.get("code", "R-??"),
                        field=field,
                        observed_value=value,
                    )
                )

        # Build rule execution trace
        trace_items = []
        for entry in rule_execution_trace:
            trace_items.append(
                RuleExecutionTrace(
                    code=entry.get("code", "R-??"),
                    name=entry.get("name", "Unnamed"),
                    stage=entry.get("stage", "base"),
                    status=entry.get("status", "PASS"),
                    score=entry.get("score", 0),
                    severity=entry.get("severity", "N/A"),
                    triggered=entry.get("triggered", False),
                )
            )

        query_timestamp = datetime.now(UTC)
        timeline_items = InvestigationContextBuilder._build_timeline(
            decoded=decoded,
            history_records=history_records or [],
            triggered_rules=triggered_rules,
            contextual_updates=timeline_updates or [],
            investigation_created_at=query_timestamp.isoformat(),
        )

        # Build risk breakdown (now based on overall investigation risk)
        risk_breakdown = RiskBreakdown(
            total_score=overall_investigation_risk.get("score", transaction_risk.score),
            rule_contributions=[
                {"code": r.code, "score": r.score, "triggered": r.triggered} for r in rule_results
            ],
            capped_at_100=transaction_risk.capped or behaviour_risk.capped or False,
        )

        # Build reconciliation
        recon = None
        if reconciliation:
            recon = Reconciliation(
                asset=reconciliation.get("asset"),
                on_chain_total=float(reconciliation.get("on_chain_total", 0) or 0),
                off_chain_total=float(reconciliation.get("off_chain_total", 0) or 0),
                delta=float(reconciliation.get("recon_delta", 0) or 0),
                reconciled=reconciliation.get("reconciled", False),
                mismatch=reconciliation.get("mismatch", False),
                severity=reconciliation.get("severity", "NONE"),
            )

        # Assemble the full context with FOUR INDEPENDENT RISK SCORES
        context = InvestigationContext(
            lookup_hash=lookup_hash,
            query_timestamp=query_timestamp,
            transaction=transaction,
            customer=customer,
            transaction_risk=transaction_risk,
            behaviour_risk=behaviour_risk,
            customer_risk=customer_risk_obj,
            overall_investigation_risk=overall_investigation_risk,
            historical_transactions=historical,
            timeline=timeline_items or None,
            triggered_rules=rule_results,
            rule_execution_trace=trace_items,
            evidence=evidence_items,
            risk_breakdown=risk_breakdown,
            reconciliation=recon,
            history_check_applied=history_check_applied,
            requires_deep_investigation=overall_investigation_risk.get("level")
            in {"High Review", "Immediate Investigation"},
            # Preserve legacy data for backward compatibility
            legacy_decoded=decoded,
            legacy_enriched=enriched,
            legacy_history_context=history_context,
        )

        return context

