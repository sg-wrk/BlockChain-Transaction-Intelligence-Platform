"""
InvestigationContext domain model: a single unified object representing 
the complete investigation of a transaction.

This model centralizes all investigation data, replacing fragmented module-specific 
data structures. Downstream modules (rules, narrator, reports) consume this context 
instead of constructing their own views.
"""

from datetime import UTC, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class TransactionDetails(BaseModel):
    """Core transaction metadata and decoded on-chain/off-chain data."""

    hash: str = Field(..., description="Transaction hash (lookup key)")
    transaction_id: Optional[str] = Field(None, description="Decoded transaction ID")
    scenario_hash: Optional[str] = Field(None, description="Scenario ID for seed data")
    client_id: Optional[str] = Field(None, description="Client identifier")
    amount: Optional[float] = Field(None, description="Transaction amount")
    datetime: Optional[str] = Field(None, description="Transaction timestamp")
    hour: Optional[int] = Field(None, description="Hour of day (0-23)")
    summary: str = Field(..., description="Human-readable summary of the transaction")
    pattern: Optional[str] = Field(None, description="Transaction pattern (cycling, recon_break, etc.)")
    duplicate_po: Optional[bool] = Field(False, description="Duplicate PO reference flag")
    oracle_status: Optional[str] = Field(None, description="Oracle validation status")
    mint_status: Optional[str] = Field(None, description="Mint operation status")
    # Decoded on-chain identity (deterministic ABI decode).
    method: Optional[str] = Field(None, description="Decoded contract method name")
    method_id: Optional[str] = Field(None, description="4-byte function selector")
    method_signature: Optional[str] = Field(None, description="Full method signature")
    decoded_params: Optional[Dict[str, Any]] = Field(None, description="Decoded calldata parameters")
    wallet: Optional[str] = Field(None, description="Originating wallet address (from)")
    to_address: Optional[str] = Field(None, description="Destination address (to)")
    counterparty: Optional[str] = Field(None, description="Counterparty wallet address")
    token: Optional[str] = Field(None, description="Token symbol (e.g. GBPT)")
    network: Optional[str] = Field(None, description="Network identifier (e.g. Hyperledger Fabric)")
    block_number: Optional[Any] = Field(None, description="Block number")
    block_timestamp: Optional[str] = Field(None, description="Raw block timestamp (hex)")
    settlement_reference: Optional[str] = Field(None, description="Off-chain settlement reference")
    onchain_data: Optional[Dict[str, Any]] = Field(None, description="Raw on-chain transaction data")


class CustomerDetails(BaseModel):
    """Customer profile and KYC data."""

    client_id: str = Field(..., description="Client identifier")
    name: Optional[str] = Field(None, description="Customer name (encrypted at rest)")
    wallet_address: Optional[str] = Field(None, description="Customer wallet address")
    expected_window_start: Optional[int] = Field(None, description="Expected business hours start")
    expected_window_end: Optional[int] = Field(None, description="Expected business hours end")
    balance: Optional[float] = Field(None, description="Current account balance")
    daily_limit: Optional[float] = Field(None, description="Daily transaction limit")
    kyc_status: Optional[str] = Field(None, description="KYC status code")
    risk_tier: Optional[str] = Field(None, description="Customer risk tier")
    segment: Optional[str] = Field(None, description="Customer segment")
    relationship_manager: Optional[str] = Field(None, description="Assigned relationship manager")
    token: Optional[str] = Field(None, description="Primary token held")
    expected_behaviour: Optional[Dict[str, Any]] = Field(None, description="Expected behaviour profile")


class RiskContributor(BaseModel):
    """Reusable explainability item for risk score contributions."""

    code: str = Field(..., description="Contributor code (rule or derived signal code)")
    label: str = Field(..., description="Human-readable contributor label")
    points: int = Field(..., description="Signed contribution points")
    name: Optional[str] = Field(None, description="Backward-compatible contributor name")
    score: Optional[int] = Field(None, description="Backward-compatible contributor score")
    severity: str = Field("INFO", description="Contributor severity")
    source: str = Field("unknown", description="Source domain for this contributor")
    detail: Optional[str] = Field(None, description="Optional detail explaining this contribution")

    def model_post_init(self, __context: Any) -> None:
        if self.name is None:
            self.name = self.label
        if self.score is None:
            self.score = self.points


class RiskAssessment(BaseModel):
    """A risk score and level for a specific context (transaction, customer, etc.)."""

    score: int = Field(..., description="Risk score 0-100")
    level: str = Field(..., description="Risk level (Record Only, Monitor, High Review, Immediate Investigation)")
    raw_score: Optional[int] = Field(None, description="Score before capping at 100")
    capped: Optional[bool] = Field(None, description="Whether raw score exceeded 100")
    contributors: List[RiskContributor] = Field(
        default_factory=list,
        description="Explainability contributors for this score",
    )
    explanation: str = Field("", description="Human-readable summary of the score")


class BehaviourRiskAssessment(BaseModel):
    """Rolling behaviour risk for the customer over a time window."""

    score: int = Field(..., description="Behaviour risk score 0-100")
    level: str = Field(..., description="Risk level")
    raw_score: Optional[int] = Field(None, description="Score before capping at 100")
    capped: Optional[bool] = Field(None, description="Whether raw score exceeded 100")
    contributors: List[RiskContributor] = Field(
        default_factory=list,
        description="Explainability contributors for this score",
    )
    factors: Optional[List[Dict[str, Any]]] = Field(None, description="Weighted factors (alert_rate, recon_breaks, etc.)")
    explanation: str = Field("", description="Human-readable summary of the score")


class HistoricalTransactions(BaseModel):
    """Historical transaction context window."""

    history_found: bool = Field(..., description="Whether history was retrieved")
    window_days: int = Field(..., description="Size of history window in days")
    window_start: Optional[str] = Field(None, description="Start timestamp of window")
    window_end: Optional[str] = Field(None, description="End timestamp of window")
    tx_count: int = Field(0, description="Count of transactions in window")
    cycling_count: int = Field(0, description="Count of cycling patterns")
    recon_break_count: int = Field(0, description="Count of reconciliation breaks")
    duplicate_po_count: int = Field(0, description="Count of duplicate PO references")
    off_hours_ratio: float = Field(0.0, description="Ratio of off-hours transactions")
    prior_alerts_count: int = Field(0, description="Count of prior alerts")
    source: str = Field("unknown", description="Data source (postgres, local_jsonl, skipped)")


class TimelineEntry(BaseModel):
    """Timeline annotation for the investigation."""

    event: str
    timestamp: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


class RuleResult(BaseModel):
    """Result of evaluating a single deterministic rule."""

    code: str = Field(..., description="Rule code (R-01, etc.)")
    name: str = Field(..., description="Rule name")
    description: str = Field("", description="Plain-English explanation of the rule")
    triggered: bool = Field(..., description="Whether the rule fired")
    stage: str = Field(..., description="Rule stage (base or contextual)")
    severity: str = Field(..., description="Severity level (LOW, MEDIUM, HIGH, CRITICAL)")
    score: int = Field(..., description="Score contribution if triggered")
    evidence: Optional[Dict[str, Any]] = Field(None, description="Evidence supporting the rule")


class RuleExecutionTrace(BaseModel):
    """Execution trace for a rule (deterministic proof)."""

    code: str
    name: str
    stage: str
    status: str = Field(..., description="PASS (did not fire), FAIL (fired), or SKIPPED")
    score: int
    severity: str
    triggered: bool


class ContextualPipelineResult(BaseModel):
    """Reusable result contract for contextual-rule execution."""

    triggered_rules: List[Dict[str, Any]] = Field(default_factory=list)
    evidence: List[Dict[str, Any]] = Field(default_factory=list)
    behaviour_score: Dict[str, Any] = Field(default_factory=dict)
    timeline_updates: List[TimelineEntry] = Field(default_factory=list)
    rule_execution_trace: List[Dict[str, Any]] = Field(default_factory=list)


class AIContextPayload(BaseModel):
    """Structured prompt data prepared for AI narrative generation."""

    transaction_summary: Dict[str, Any] = Field(default_factory=dict)
    behaviour_summary: Dict[str, Any] = Field(default_factory=dict)
    customer_summary: Dict[str, Any] = Field(default_factory=dict)
    triggered_rules: List[Dict[str, Any]] = Field(default_factory=list)
    evidence: List[Dict[str, Any]] = Field(default_factory=list)
    timeline: List[Dict[str, Any]] = Field(default_factory=list)
    risk_breakdown: Dict[str, Any] = Field(default_factory=dict)
    recommendations: List[Dict[str, Any]] = Field(default_factory=list)


class EvidenceItem(BaseModel):
    """A single piece of evidence supporting a rule finding."""

    rule_code: str
    field: str
    observed_value: Any
    threshold_or_reference: Optional[Any] = None
    detail: Optional[str] = None


class RiskBreakdown(BaseModel):
    """Explicit breakdown of how the transaction risk score was computed."""

    total_score: int
    rule_contributions: List[Dict[str, Any]] = Field(..., description="List of {rule_code, score, triggered}")
    capped_at_100: bool


class Recommendation(BaseModel):
    """Actionable recommendation based on the investigation."""

    audience: str = Field(..., description="Target audience (compliance_officer, relationship_manager, etc.)")
    action: str = Field(..., description="Recommended action")
    urgency: str = Field(..., description="Urgency level")
    rationale: Optional[str] = None


class Reconciliation(BaseModel):
    """On-chain vs off-chain ledger reconciliation."""

    asset: Optional[str] = None
    on_chain_total: float
    off_chain_total: float
    delta: float
    reconciled: bool
    mismatch: bool
    severity: str


class InvestigationContext(BaseModel):
    """
    Complete investigation context: a single unified object representing
    the full investigation of a transaction and its surrounding context.
    
    Risk Assessment: Four independent scores
    1. Transaction Risk: Based on current transaction characteristics only
    2. Behaviour Risk: Based on customer historical patterns (merged warehouse + same-day)
    3. Customer Risk: Based on customer profile and investigation history
    4. Overall Investigation Risk: Weighted combination of the three above
    """

    model_config = ConfigDict(populate_by_name=True)

    # Investigation metadata
    lookup_hash: str = Field(..., description="The transaction hash being investigated")
    query_timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    # Core details
    transaction: TransactionDetails
    customer: CustomerDetails

    # Four independent risk assessments (new architecture)
    transaction_risk: RiskAssessment = Field(..., description="Risk from current transaction only")
    behaviour_risk: RiskAssessment = Field(..., description="Risk from customer historical patterns")
    customer_risk: BehaviourRiskAssessment = Field(..., description="Risk from customer profile and investigation history")
    overall_investigation_risk: Dict[str, Any] = Field(..., description="Weighted combination of all three risks")

    # Historical context
    historical_transactions: HistoricalTransactions
    timeline: Optional[List[TimelineEntry]] = None

    # Deterministic rules and evidence
    triggered_rules: List[RuleResult]
    rule_execution_trace: List[RuleExecutionTrace]
    evidence: List[EvidenceItem]
    risk_breakdown: RiskBreakdown

    # Ledger reconciliation
    reconciliation: Optional[Reconciliation] = None

    # Recommendations (per-audience)
    recommendations: List[Recommendation] = Field(default_factory=list)

    # Flags and metadata
    history_check_applied: bool
    requires_deep_investigation: bool = Field(False, description="Whether this case warrants escalation")

    # Blockchain verification (Hyperledger Fabric). Only True when the
    # transaction was actually confirmed on the ledger for this investigation
    # (or served from a same-session verified cache). Stays False in seed mode.
    blockchain_verified: bool = Field(False, description="True only when confirmed on the Hyperledger Fabric ledger")
    blockchain_source: Optional[str] = Field(None, description="Where verification came from: hyperledger_fabric, hyperledger_fabric_cache, or seed")

    # Legacy fields stored as private attributes for backward compatibility
    legacy_decoded: Optional[Dict[str, Any]] = Field(None, description="Original decoded data")
    legacy_enriched: Optional[Dict[str, Any]] = Field(None, description="Original enriched data")
    legacy_history_context: Optional[Dict[str, Any]] = Field(None, description="Original history context")

    def to_dict_for_api(self) -> Dict[str, Any]:
        """
        Convert to a dict suitable for API responses.
        Maintains backward compatibility with existing contracts.
        """
        return self.model_dump(
            mode="python",
            exclude={
                "legacy_decoded",
                "legacy_enriched",
                "legacy_history_context",
            },
            by_alias=False,
        )

    def to_dict_legacy(self) -> Dict[str, Any]:
        """
        Convert to legacy flat dict format for backward compatibility during transition.
        
        BE-P3 optimization: Serialize timeline once instead of redundantly for both
        "timeline" and "timeline_updates" fields.
        """
        customer_risk_payload = self.customer_risk.model_dump()
        customer_risk_payload.setdefault("customer_risk_score", customer_risk_payload.get("score", 0))
        customer_risk_payload.setdefault("customer_risk_level", customer_risk_payload.get("level", "Record Only"))
        
        # BE-P3: Compute timeline dump once
        timeline_dump = [t.model_dump() for t in self.timeline] if self.timeline else []
        
        # Compute rule arrays once
        all_rules_dump = [r.model_dump() for r in self.triggered_rules]
        base_rules_dump = [r.model_dump() for r in self.triggered_rules if r.stage == "base"]
        contextual_rules_dump = [r.model_dump() for r in self.triggered_rules if r.stage == "contextual"]

        return {
            "hash": self.lookup_hash,
            "decoded": self.legacy_decoded or {},
            "enriched": self.legacy_enriched or {},
            "triggered_rules": all_rules_dump,
            "base_triggered_rules": base_rules_dump,
            "contextual_triggered_rules": contextual_rules_dump,
            "transaction_risk": self.transaction_risk.model_dump(),
            "behaviour_risk": self.behaviour_risk.model_dump(),
            "customer_risk": customer_risk_payload,
            "overall_investigation_risk": self.overall_investigation_risk,
            "reconciliation": self.reconciliation.model_dump() if self.reconciliation else {},
            "rule_execution_trace": [t.model_dump() for t in self.rule_execution_trace],
            "timeline": timeline_dump,
            "timeline_updates": timeline_dump,  # Reuse computed dump
            "history_context": self.legacy_history_context or {},
            "history_check_applied": self.history_check_applied,
            "summary": self.transaction.summary,
            "risk_score": self.overall_investigation_risk.get("score", self.transaction_risk.score),
            "risk_level": self.overall_investigation_risk.get("level", self.transaction_risk.level),
        }
