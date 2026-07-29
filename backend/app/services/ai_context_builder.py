"""Builds structured AI narrative context from InvestigationContext."""

from typing import Any, Dict, List

from app.core.audience_profiles import get_audience_profile, normalize_audience
from app.core.investigation_context import AIContextPayload, InvestigationContext


class AIContextBuilder:
    """Prepare safe, structured narrative context from InvestigationContext."""

    def build(self, investigation: InvestigationContext, audience: str | None = None) -> AIContextPayload:
        audience_key = normalize_audience(audience)
        profile = get_audience_profile(audience_key)
        visibility = profile.get("information_visibility", {})

        tx = investigation.transaction
        customer = investigation.customer

        transaction_summary: Dict[str, Any] = {
            "hash": investigation.lookup_hash,
            "summary": tx.summary,
            "amount": tx.amount,
            "datetime": tx.datetime,
            "pattern": tx.pattern,
            # On-chain identity decoded deterministically (Phase B decoder).
            "method": tx.method,
            "method_signature": tx.method_signature,
            "token": tx.token,
            "network": tx.network,
            "block_number": tx.block_number,
            "counterparty": tx.counterparty,
            "settlement_reference": tx.settlement_reference,
            "wallet": tx.wallet if visibility.get("show_customer_name", True) else None,
            "transaction_risk": {
                "score": investigation.transaction_risk.score,
                "level": investigation.transaction_risk.level,
                "explanation": investigation.transaction_risk.explanation,
                "contributors": [c.model_dump() for c in investigation.transaction_risk.contributors],
            },
            "overall_investigation_risk": investigation.overall_investigation_risk,
        }

        behaviour_summary: Dict[str, Any] = {
            "window_days": investigation.historical_transactions.window_days,
            "history_found": investigation.historical_transactions.history_found,
            "tx_count": investigation.historical_transactions.tx_count,
            "cycling_count": investigation.historical_transactions.cycling_count,
            "recon_break_count": investigation.historical_transactions.recon_break_count,
            "duplicate_po_count": investigation.historical_transactions.duplicate_po_count,
            "off_hours_ratio": investigation.historical_transactions.off_hours_ratio,
            "behaviour_risk": {
                "score": investigation.behaviour_risk.score,
                "level": investigation.behaviour_risk.level,
                "explanation": investigation.behaviour_risk.explanation,
                "contributors": [c.model_dump() for c in investigation.behaviour_risk.contributors],
            },
        }

        customer_summary: Dict[str, Any] = {
            "client_id": customer.client_id,
            "name": customer.name if visibility.get("show_customer_name", True) else None,
            "wallet_address": customer.wallet_address if visibility.get("show_customer_name", True) else None,
            "kyc_status": customer.kyc_status,
            "risk_tier": customer.risk_tier,
            "segment": customer.segment,
            "relationship_manager": customer.relationship_manager,
            "token": customer.token,
            "expected_behaviour": customer.expected_behaviour,
            "expected_window": {
                "start": customer.expected_window_start,
                "end": customer.expected_window_end,
            },
            "customer_risk": {
                "score": investigation.customer_risk.score,
                "level": investigation.customer_risk.level,
                "explanation": investigation.customer_risk.explanation,
                "contributors": [c.model_dump() for c in investigation.customer_risk.contributors],
                "factors": investigation.customer_risk.factors or [],
            },
        }

        triggered_rules = [r.model_dump() for r in investigation.triggered_rules]
        evidence = [e.model_dump() for e in investigation.evidence]
        timeline = [t.model_dump() for t in (investigation.timeline or [])]

        risk_breakdown: Dict[str, Any] = {
            "overall": investigation.overall_investigation_risk,
            "transaction": investigation.transaction_risk.model_dump(),
            "behaviour": investigation.behaviour_risk.model_dump(),
            "customer": investigation.customer_risk.model_dump(),
            "rule_contributions": investigation.risk_breakdown.rule_contributions,
        }

        recommendations: List[Dict[str, Any]] = [r.model_dump() for r in investigation.recommendations]

        if not visibility.get("show_triggered_rules", True):
            triggered_rules = []

        if not visibility.get("show_evidence_details", True):
            evidence = []
            risk_breakdown.pop("rule_contributions", None)

        if not visibility.get("show_internal_model_details", True):
            transaction_summary["transaction_risk"]["contributors"] = []
            behaviour_summary["behaviour_risk"]["contributors"] = []
            customer_summary["customer_risk"]["contributors"] = []
            customer_summary["customer_risk"]["factors"] = []

        recommendations = [item for item in recommendations if item.get("audience") == audience_key]

        return AIContextPayload(
            transaction_summary=transaction_summary,
            behaviour_summary=behaviour_summary,
            customer_summary=customer_summary,
            triggered_rules=triggered_rules,
            evidence=evidence,
            timeline=timeline,
            risk_breakdown=risk_breakdown,
            recommendations=recommendations,
        )
