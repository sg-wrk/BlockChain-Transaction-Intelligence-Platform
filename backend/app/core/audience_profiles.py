"""Centralized audience profiles for investigation, narrative, and reporting behavior."""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict, List

DEFAULT_AUDIENCE = "compliance_officer"

AUDIENCE_ALIASES: Dict[str, str] = {
    "external_auditor": "internal_auditor",
    "auditor": "internal_auditor",
}

AUDIENCE_PROFILES: Dict[str, Dict[str, Any]] = {
    "compliance_officer": {
        "id": "compliance_officer",
        "label": "Compliance Officer",
        "system_template": "compliance_officer.system.txt",
        "purpose": "Investigate suspicious customer activity and determine whether enhanced review or escalation is required.",
        "information_visibility": {
            "show_triggered_rules": True,
            "show_rule_execution_trace": True,
            "show_evidence_details": True,
            "show_internal_model_details": True,
            "show_regulatory_references": True,
            "show_customer_name": True,
            "show_reconciliation_detail": True,
            "evidence_detail_level": "full",
        },
        "narrative_style": [
            "Formal",
            "Evidence-driven",
            "Objective",
            "Internal banking language",
        ],
        "recommendation_style": "Direct internal compliance actions with clear urgency and rationale.",
        "regulatory_references": [
            "AML",
            "CDD",
            "EDD",
            "KYC",
            "Ongoing Transaction Monitoring",
            "Risk-Based Approach",
        ],
        "restricted_information": [
            "No unsupported legal conclusions",
            "No speculative intent statements",
            "No invented facts",
        ],
        "report_template": {
            "title": "Compliance Report",
            "focus": [
                "Investigation",
                "Evidence",
                "Rules",
                "Recommendations",
            ],
        },
        "terminology": {
            "risk_summary_title": "Risk Summary",
            "rules_title": "Triggered Rules",
            "timeline_title": "Investigation Timeline",
            "evidence_label": "Evidence",
            "recommended_action_label": "Recommended Action",
        },
        "allowed_recommendations": [
            "Continue Monitoring",
            "Enhanced Due Diligence",
            "Escalate to Financial Crime Team",
            "Request Additional Customer Information",
        ],
    },
    "relationship_manager": {
        "id": "relationship_manager",
        "label": "Relationship Manager",
        "system_template": "relationship_manager.system.txt",
        "purpose": "Help relationship managers understand customer risk while maintaining customer relationships.",
        "information_visibility": {
            "show_triggered_rules": False,
            "show_rule_execution_trace": False,
            "show_evidence_details": False,
            "show_internal_model_details": False,
            "show_regulatory_references": False,
            "show_customer_name": True,
            "show_reconciliation_detail": False,
            "evidence_detail_level": "summary",
        },
        "narrative_style": [
            "Business-friendly",
            "Customer-focused",
            "Simple English",
        ],
        "recommendation_style": "Service-oriented guidance that protects the customer relationship and defers compliance decisions.",
        "regulatory_references": [],
        "restricted_information": [
            "Do not expose triggered rule inventory",
            "Do not expose monitoring model details",
            "Do not expose confidential compliance investigation detail",
        ],
        "report_template": {
            "title": "Relationship Manager Report",
            "focus": [
                "Customer impact",
                "Business summary",
                "Recommended engagement",
            ],
        },
        "terminology": {
            "risk_summary_title": "Customer Impact Summary",
            "rules_title": "Risk Signals",
            "timeline_title": "Activity Timeline",
            "evidence_label": "Context",
            "recommended_action_label": "Recommended Engagement",
        },
        "allowed_recommendations": [
            "Await Compliance Review",
            "Customer Contact Not Required",
            "Customer Contact Recommended",
            "Monitor Future Activity",
        ],
    },
    "internal_auditor": {
        "id": "internal_auditor",
        "label": "Internal Auditor",
        "system_template": "auditor.system.txt",
        "purpose": "Verify that the investigation process followed internal governance and is fully explainable.",
        "information_visibility": {
            "show_triggered_rules": True,
            "show_rule_execution_trace": True,
            "show_evidence_details": True,
            "show_internal_model_details": True,
            "show_regulatory_references": True,
            "show_customer_name": False,
            "show_reconciliation_detail": True,
            "evidence_detail_level": "full",
        },
        "narrative_style": [
            "Structured",
            "Evidence-based",
            "Audit-friendly",
        ],
        "recommendation_style": "Process and governance recommendations with explicit traceability.",
        "regulatory_references": [
            "AML Monitoring Governance",
            "CDD Process Control",
            "Risk-Based Approach",
        ],
        "restricted_information": [
            "Avoid customer personal information",
            "No speculative statements",
        ],
        "report_template": {
            "title": "Internal Audit Report",
            "focus": [
                "Process",
                "Evidence",
                "Traceability",
                "Decision rationale",
            ],
        },
        "terminology": {
            "risk_summary_title": "Control Risk Summary",
            "rules_title": "Executed Rule Outcomes",
            "timeline_title": "Process Timeline",
            "evidence_label": "Control Evidence",
            "recommended_action_label": "Control Recommendation",
        },
        "allowed_recommendations": [
            "Verify Escalation Governance",
            "Validate Evidence Traceability",
            "Review Decision Rationale",
            "Confirm Ongoing Monitoring Controls",
        ],
    },
    "fca_examiner": {
        "id": "fca_examiner",
        "label": "FCA Examiner",
        "system_template": "fca_examiner.system.txt",
        "purpose": "Provide an external regulatory view demonstrating that the investigation aligns with UK financial crime controls.",
        "information_visibility": {
            "show_triggered_rules": True,
            "show_rule_execution_trace": True,
            "show_evidence_details": True,
            "show_internal_model_details": False,
            "show_regulatory_references": True,
            "show_customer_name": False,
            "show_reconciliation_detail": True,
            "evidence_detail_level": "detailed",
        },
        "narrative_style": [
            "Professional",
            "Regulatory",
            "Concise",
            "Evidence-driven",
        ],
        "recommendation_style": "Regulatory control-oriented recommendations aligned to financial crime procedures.",
        "regulatory_references": [
            "FCA expectations for financial crime systems and controls",
            "AML transaction monitoring",
            "Risk-Based Approach",
            "Customer Due Diligence",
            "Enhanced Due Diligence",
            "Ongoing Monitoring",
            "Suspicious Activity Review",
        ],
        "restricted_information": [
            "Avoid legal conclusions",
            "Do not cite unsupported legislation",
            "Avoid customer personal information",
        ],
        "report_template": {
            "title": "FCA Report",
            "focus": [
                "Monitoring",
                "Controls",
                "Evidence",
                "Risk assessment",
                "Recommendations",
            ],
        },
        "terminology": {
            "risk_summary_title": "Controls Risk Summary",
            "rules_title": "Monitoring Control Triggers",
            "timeline_title": "Control Activity Timeline",
            "evidence_label": "Control Evidence",
            "recommended_action_label": "Control Recommendation",
        },
        "allowed_recommendations": [
            "Continue Ongoing Monitoring",
            "Enhanced Due Diligence Review",
            "Escalate to Financial Crime Team",
            "Request Additional Customer Information",
        ],
    },
}


def normalize_audience(audience: str | None) -> str:
    key = (audience or "").strip().lower()
    key = AUDIENCE_ALIASES.get(key, key)
    if key in AUDIENCE_PROFILES:
        return key
    return DEFAULT_AUDIENCE


def get_audience_profile(audience: str | None) -> Dict[str, Any]:
    return deepcopy(AUDIENCE_PROFILES[normalize_audience(audience)])


def list_audience_profiles() -> List[Dict[str, Any]]:
    return [deepcopy(profile) for profile in AUDIENCE_PROFILES.values()]


def filter_investigation_for_audience(investigation: Dict[str, Any], audience: str | None) -> Dict[str, Any]:
    """Apply profile-driven visibility rules without changing dashboard layout."""
    view = deepcopy(investigation)
    profile = get_audience_profile(audience)
    visibility = profile.get("information_visibility", {})

    if not visibility.get("show_triggered_rules", True):
        view["triggered_rules"] = []

    if not visibility.get("show_rule_execution_trace", True):
        view["rule_execution_trace"] = []

    if not visibility.get("show_evidence_details", True):
        view["evidence"] = []
        if isinstance(view.get("risk_breakdown"), dict):
            view["risk_breakdown"].pop("rule_contributions", None)

    if not visibility.get("show_internal_model_details", True):
        for risk_key in ("transaction_risk", "behaviour_risk", "customer_risk"):
            risk = view.get(risk_key)
            if isinstance(risk, dict):
                risk["contributors"] = []
                risk.pop("factors", None)

    if not visibility.get("show_reconciliation_detail", True):
        view["reconciliation"] = None

    if not visibility.get("show_customer_name", True):
        customer = view.get("customer")
        if isinstance(customer, dict):
            customer["name"] = None

    return view
