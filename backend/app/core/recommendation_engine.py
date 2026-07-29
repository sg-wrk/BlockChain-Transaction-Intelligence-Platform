"""RecommendationEngine: deterministic, profile-aware action guidance.

The engine uses triggered rules and risk outputs only. It does not infer intent
or produce legal conclusions. Audience-specific wording is sourced from the
central audience profile definitions.
"""

from typing import Any, Dict, List, Tuple

from app.core.audience_profiles import AUDIENCE_PROFILES
from app.core.investigation_context import Recommendation


class RecommendationEngine:
    """Maps deterministic findings to audience-specific recommendation wording."""

    URGENCY_BY_LEVEL = {
        "Immediate Investigation": "CRITICAL",
        "High Review": "HIGH",
        "Monitor": "MEDIUM",
        "Record Only": "LOW",
    }

    @staticmethod
    def generate_recommendations(
        triggered_rules: List[Dict[str, Any]],
        risk_level: str,
        transaction_risk_score: int,
    ) -> List[Recommendation]:
        recommendations: List[Recommendation] = []
        urgency = RecommendationEngine.URGENCY_BY_LEVEL.get(risk_level, "MEDIUM")
        rule_codes = {str(rule.get("code", "")) for rule in triggered_rules}

        for audience in AUDIENCE_PROFILES:
            action, rationale = RecommendationEngine._action_for_audience(
                audience=audience,
                rule_codes=rule_codes,
                risk_level=risk_level,
                transaction_risk_score=transaction_risk_score,
            )
            recommendations.append(
                Recommendation(
                    audience=audience,
                    action=action,
                    urgency=urgency,
                    rationale=rationale,
                )
            )
        return recommendations

    @staticmethod
    def _action_for_audience(
        *,
        audience: str,
        rule_codes: set[str],
        risk_level: str,
        transaction_risk_score: int,
    ) -> Tuple[str, str]:
        high_or_critical = risk_level in {"Immediate Investigation", "High Review"}
        needs_edd = bool(rule_codes.intersection({"R-02", "R-07"}))
        controls_breach = bool(rule_codes.intersection({"R-03", "R-04", "R-08"}))

        if audience == "compliance_officer":
            if controls_breach or high_or_critical:
                return (
                    "Escalate to Financial Crime Team",
                    f"Deterministic controls indicate elevated risk ({risk_level}, score {transaction_risk_score}).",
                )
            if needs_edd:
                return (
                    "Enhanced Due Diligence",
                    "Rule evidence indicates additional due diligence checks are required.",
                )
            if "R-05" in rule_codes:
                return (
                    "Request Additional Customer Information",
                    "Validation evidence is incomplete and requires additional customer context.",
                )
            return (
                "Continue Monitoring",
                "Current deterministic evidence supports continued monitoring without immediate escalation.",
            )

        if audience == "relationship_manager":
            if high_or_critical:
                return (
                    "Await Compliance Review",
                    "Compliance review is in progress; customer engagement should follow compliance direction.",
                )
            if needs_edd:
                return (
                    "Customer Contact Recommended",
                    "Additional context from the customer may support routine due diligence follow-up.",
                )
            if not rule_codes:
                return (
                    "Customer Contact Not Required",
                    "No deterministic control triggers require customer outreach at this stage.",
                )
            return (
                "Monitor Future Activity",
                "Maintain routine account oversight and wait for further compliance updates.",
            )

        if audience == "internal_auditor":
            if high_or_critical:
                return (
                    "Verify Escalation Governance",
                    "Confirm that escalation controls were executed according to internal policy timelines.",
                )
            if rule_codes:
                return (
                    "Validate Evidence Traceability",
                    "Ensure each triggered rule is traceable to deterministic evidence and timestamps.",
                )
            return (
                "Review Decision Rationale",
                "Confirm that the record-only outcome is supported by available deterministic evidence.",
            )

        # fca_examiner
        if high_or_critical:
            return (
                "Escalate to Financial Crime Team",
                "Observed controls and risk level support escalation under the firm's financial crime procedures.",
            )
        if needs_edd:
            return (
                "Enhanced Due Diligence Review",
                "Control outcomes indicate that enhanced due diligence should be evidenced and documented.",
            )
        return (
            "Continue Ongoing Monitoring",
            "Current deterministic outcomes support ongoing monitoring within the risk-based control framework.",
        )
