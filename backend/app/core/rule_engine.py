from typing import Any, Dict, List

from app.rules import RuleRegistry, get_default_rule_registry


def evaluate_rules(transaction: Dict[str, Any], client: Dict[str, Any], history: Dict[str, Any] | None = None) -> List[Dict[str, Any]]:
    """Evaluate base rules (and optionally contextual rules) in stable order."""
    registry = get_default_rule_registry()
    rules = registry.evaluate_base(transaction, client)
    if history:
        rules.extend(registry.evaluate_contextual(transaction, history))
    return rules


def _risk_level(score: int) -> str:
    if score < 20:
        return "Record Only"
    if score < 40:
        return "Monitor"
    if score < 70:
        return "High Review"
    return "Immediate Investigation"


def calculate_risk(rules: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Transaction risk: score for the single transaction under review."""
    raw_score = sum(int(rule["score"]) for rule in rules)
    score = min(raw_score, 100)
    return {
        "risk_score": score,
        "risk_level": _risk_level(score),
        "risk_score_raw": raw_score,
        "risk_score_capped": raw_score > 100,
    }


def _saturate(count: float, half: float) -> float:
    """Map an unbounded event count to a bounded signal in [0, 1).

    Uses count / (count + half): the signal reaches 0.5 at `half` events and
    approaches (but never reaches) 1 as the count grows. This gives diminishing
    returns so a customer with many bad events scores higher than one with a few,
    without the signal exploding with transaction volume.
    """
    if count <= 0:
        return 0.0
    return count / (count + half)


def _rate(numerator: float, denominator: float) -> float:
    """Proportion in [0, 1]; 0 when there is no activity to divide by."""
    if denominator <= 0:
        return 0.0
    return min(numerator / denominator, 1.0)


def _normalize_triggered_rules(rules: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Normalize rule rows to only those that contributed to a score.

    Registry evaluate_* APIs return only triggered rules and do not include a
    `triggered` flag. Some tests/fixtures include this flag explicitly. Treat a
    missing flag as triggered to preserve existing behavior.
    """
    normalized: List[Dict[str, Any]] = []
    for rule in rules:
        if rule.get("triggered", True):
            normalized.append(rule)
    return normalized


def _rule_summary(rule: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "code": rule.get("code"),
        "label": rule.get("name"),
        "points": int(rule.get("score", 0)),
        "name": rule.get("name"),
        "score": int(rule.get("score", 0)),
        "severity": rule.get("severity", "UNKNOWN"),
        "source": rule.get("source", "unknown"),
    }


def calculate_transaction_risk(rules: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Transaction Risk: Score for all rules triggered on the investigated case.
    
    This score reflects the deterministic controls that fired for the transaction
    under review, including contextual/pattern rules when they trigger for the
    same case.
    
    Returns:
        - score: Risk score (0-100)
        - level: Risk level (Record Only, Monitor, High Review, Immediate Investigation)
        - triggered_rules: List of rules that contributed to this score
        - explanation: Human-readable summary
    """
    triggered = _normalize_triggered_rules(rules)
    raw_score = sum(int(r["score"]) for r in triggered)
    score = min(raw_score, 100)
    level = _risk_level(score)
    
    explanation = f"Transaction evaluated against {len(rules)} deterministic controls for this case. " + (
        f"{len(triggered)} rules triggered." if triggered else "No deterministic flags."
    )
    
    contributors = [_rule_summary(r) for r in triggered]

    return {
        "score": score,
        "level": level,
        "raw_score": raw_score,
        "capped_at_100": raw_score > 100,
        "contributors": contributors,
        "explanation": explanation,
    }


def calculate_behaviour_risk(rules: List[Dict[str, Any]], history_context: Dict[str, Any]) -> Dict[str, Any]:
    """Behaviour Risk: Score based on customer HISTORICAL transaction patterns.
    
    Evaluates patterns across the customer's transaction history (cycling, reconciliation
    breaks, off-hours activity, duplicate POs). Contextual rules only.
    
    Returns:
        - score: Risk score (0-100)
        - level: Risk level
        - triggered_rules: List of contextual rules that contributed
        - explanation: Human-readable summary
    """
    # Contextual rules are those that look at history, not immediate transaction
    contextual_triggered = _normalize_triggered_rules(rules)
    raw_score = sum(int(r["score"]) for r in contextual_triggered)
    score = min(raw_score, 100)
    level = _risk_level(score)
    
    window_days = int(history_context.get("window_days", 0))
    tx_count = int(history_context.get("tx_count_window", 0))
    
    explanation = (
        f"Customer behaviour over {window_days} days ({tx_count} transactions). "
        + (f"{len(contextual_triggered)} pattern rules triggered." if contextual_triggered else "No patterns detected.")
    )
    
    contributors = [_rule_summary(r) for r in contextual_triggered]

    return {
        "score": score,
        "level": level,
        "raw_score": raw_score,
        "capped_at_100": raw_score > 100,
        "contributors": contributors,
        "explanation": explanation,
    }


def calculate_customer_risk(features: Dict[str, Any]) -> Dict[str, Any]:
    """Customer Risk: Score based on PROFILE and PREVIOUS INVESTIGATIONS.

    Distinct from transaction and behaviour risk - reflects the customer's inherent risk
    profile based on their account characteristics, KYC status, and investigation history.
    A low-risk transaction can still belong to a high-risk customer (and vice versa).

    Unlike a per-transaction score (a bounded set of rules), this aggregates over
    many transactions, so a naive "sum points then cap at 100" saturates to 100
    for any active customer and stops discriminating. Instead each signal is
    normalised to [0, 1] and combined as a weighted average whose weights sum to
    1.0, so the result is mathematically bounded to [0, 100] regardless of volume:

        - alert_rate  : share of the customer's transactions that raised an alert
                        (a rate, so volume does not inflate it). Falls back to a
                        saturating count if the window size is unknown.
        - recon_break : saturating count (a single break is already serious).
        - off_hours   : ratio of off-hours activity (already [0, 1]).
        - cycling     : saturating count of cycling events.
        - duplicate_po: saturating count of duplicate PO references.
    
    Returns:
        - score: Customer risk score (0-100)
        - level: Risk level
        - factors: Breakdown of contributing factors
        - explanation: Human-readable summary
    """
    tx_count = int(features.get("tx_count_window", 0))
    prior_alerts = int(features.get("prior_alerts_window", 0))
    recon_break_count = int(features.get("recon_break_count_window", 0))
    cycling_count = int(features.get("cycling_count_window", 0))
    duplicate_po_count = int(features.get("duplicate_po_count_window", 0))
    off_hours_ratio = float(features.get("off_hours_ratio_window", 0.0))

    alert_value = _rate(prior_alerts, tx_count) if tx_count > 0 else _saturate(prior_alerts, 2)

    # (factor, weight, normalised value in [0, 1]); weights sum to 1.0
    components = [
        {"factor": "alert_rate", "weight": 0.30, "value": round(alert_value, 4)},
        {"factor": "recon_breaks", "weight": 0.25, "value": round(_saturate(recon_break_count, 1), 4)},
        {"factor": "off_hours", "weight": 0.20, "value": round(min(off_hours_ratio, 1.0), 4)},
        {"factor": "cycling", "weight": 0.15, "value": round(_saturate(cycling_count, 2), 4)},
        {"factor": "duplicate_po", "weight": 0.10, "value": round(_saturate(duplicate_po_count, 2), 4)},
    ]
    score = round(100 * sum(c["weight"] * c["value"] for c in components))
    level = _risk_level(score)
    
    explanation = (
        f"Customer profile based on {tx_count} historical transactions. "
        f"Alert rate: {prior_alerts}/{tx_count}. "
        f"Patterns: {recon_break_count} recon breaks, {cycling_count} cycling, {duplicate_po_count} duplicate POs."
    )

    contributing_rules = [
        {
            "code": f"C-{component['factor'].upper()}",
            "label": component["factor"].replace("_", " ").title(),
            "points": round(component["value"] * 100),
            "name": component["factor"],
            "score": round(component["value"] * 100),
            "severity": "INFO",
            "source": "customer_profile",
            "weight": component["weight"],
            "value": component["value"],
        }
        for component in components
    ]

    return {
        "score": score,
        "level": level,
        "raw_score": score,
        "capped_at_100": False,
        "contributors": contributing_rules,
        "factors": components,
        "explanation": explanation,
        # Backward compatibility for existing consumers.
        "customer_risk_score": score,
        "customer_risk_level": level,
    }


def calculate_overall_investigation_risk(
    transaction_risk: Dict[str, Any],
    behaviour_risk: Dict[str, Any],
    customer_risk: Dict[str, Any]
) -> Dict[str, Any]:
    """Overall Investigation Risk: Weighted combination of three independent risk types.
    
    Combines:
    - Transaction Risk (40% weight): Immediate red flags in current transaction
    - Behaviour Risk (35% weight): Patterns in customer's transaction history
    - Customer Risk (25% weight): Customer profile and investigation history
    
    Weights can be adjusted based on business policy. The result represents the
    combined risk of this specific investigation for this specific customer.
    
    Returns:
        - score: Combined risk score (0-100)
        - level: Overall risk level
        - breakdown: Contribution of each risk type
        - explanation: Human-readable summary
    """
    tx_score = transaction_risk.get("score", 0)
    behaviour_score = behaviour_risk.get("score", 0)
    customer_score = customer_risk.get("score", 0)

    def _contributors(payload: Dict[str, Any]) -> List[Dict[str, Any]]:
        # Support both names used across the codebase/tests.
        rows = payload.get("contributing_rules")
        if rows is None:
            rows = payload.get("contributors", [])
        return rows if isinstance(rows, list) else []
    
    # Weights: can be adjusted by business policy
    tx_weight = 0.40
    behaviour_weight = 0.35
    customer_weight = 0.25
    
    # Weighted average
    overall_score = round(
        tx_weight * tx_score +
        behaviour_weight * behaviour_score +
        customer_weight * customer_score
    )
    overall_level = _risk_level(overall_score)
    
    breakdown = [
        {
            "type": "transaction",
            "score": tx_score,
            "level": transaction_risk.get("level"),
            "weight": tx_weight,
            "contributing_rules": _contributors(transaction_risk),
        },
        {
            "type": "behaviour",
            "score": behaviour_score,
            "level": behaviour_risk.get("level"),
            "weight": behaviour_weight,
            "contributing_rules": _contributors(behaviour_risk),
        },
        {
            "type": "customer",
            "score": customer_score,
            "level": customer_risk.get("level"),
            "weight": customer_weight,
            "contributing_rules": _contributors(customer_risk),
        },
    ]
    
    explanation = (
        f"Overall risk combines: Transaction ({tx_score} × {tx_weight}) + "
        f"Behaviour ({behaviour_score} × {behaviour_weight}) + "
        f"Customer ({customer_score} × {customer_weight}) = {overall_score}"
    )
    
    return {
        "score": overall_score,
        "level": overall_level,
        "raw_score": overall_score,
        "capped_at_100": False,
        "contributing_rules": breakdown,
        "breakdown": breakdown,
        "explanation": explanation,
    }


def evaluate_reconciliation(ledger: Dict[str, Any]) -> Dict[str, Any]:
    """Reconcile off-chain ledger balance against the on-chain total.

    On-chain proves what actually settled; off-chain is what the bank's books say.
    A non-zero delta means the two disagree - the core signal behind R-04.
    """
    off_chain = float(ledger.get("off_chain_total", 0) or 0)
    on_chain = float(ledger.get("on_chain_total", 0) or 0)
    delta = round(off_chain - on_chain, 2)
    abs_delta = abs(delta)

    if abs_delta == 0:
        severity = "NONE"
    elif on_chain > 0 and abs_delta >= 0.05 * on_chain:
        severity = "CRITICAL"
    elif on_chain > 0 and abs_delta >= 0.01 * on_chain:
        severity = "HIGH"
    else:
        severity = "LOW"

    return {
        "asset": ledger.get("asset"),
        "off_chain_total": off_chain,
        "on_chain_total": on_chain,
        "recon_delta": delta,
        "reconciled": abs_delta == 0,
        "mismatch": abs_delta > 0,
        "severity": severity,
    }


class RuleEngine:
    """Injectable facade over the deterministic rule and scoring functions.
    
    Provides three risk calculation methods:
    1. calculate_transaction_risk() - Current transaction characteristics only
    2. calculate_behaviour_risk() - Customer historical patterns from merged history
    3. calculate_customer_risk() - Customer profile and investigation history
    4. calculate_overall_investigation_risk() - Weighted combination of all three
    """

    def __init__(self, registry: RuleRegistry | None = None) -> None:
        self._registry = registry or get_default_rule_registry()

    def evaluate_base_rules_with_trace(
        self, transaction: Dict[str, Any], client: Dict[str, Any]
    ) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        return self._registry.evaluate_base_with_trace(transaction, client)

    def evaluate_contextual_rules_with_trace(
        self, transaction: Dict[str, Any], history: Dict[str, Any]
    ) -> tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        return self._registry.evaluate_contextual_with_trace(transaction, history)

    def describe_rules(self, stage: str | None = None) -> List[Dict[str, Any]]:
        return self._registry.describe_rules(stage)

    # New: Four independent risk calculations
    def calculate_transaction_risk(self, base_rules: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Transaction Risk: Score based ONLY on current transaction."""
        return calculate_transaction_risk(base_rules)

    def calculate_behaviour_risk(
        self, contextual_rules: List[Dict[str, Any]], history_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Behaviour Risk: Score based on customer historical patterns."""
        return calculate_behaviour_risk(contextual_rules, history_context)

    def calculate_customer_risk(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Customer Risk: Score based on customer profile and investigation history."""
        return calculate_customer_risk(features)

    def calculate_overall_investigation_risk(
        self,
        transaction_risk: Dict[str, Any],
        behaviour_risk: Dict[str, Any],
        customer_risk: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Overall Investigation Risk: Weighted combination of three risk types."""
        return calculate_overall_investigation_risk(transaction_risk, behaviour_risk, customer_risk)

    # Legacy: Backward compatibility
    def calculate_risk(self, rules: List[Dict[str, Any]]) -> Dict[str, Any]:
        """[DEPRECATED] Use calculate_transaction_risk() instead.
        
        Kept for backward compatibility. Calculates risk from combined rules.
        """
        return calculate_risk(rules)

    def evaluate_reconciliation(self, ledger: Dict[str, Any]) -> Dict[str, Any]:
        return evaluate_reconciliation(ledger)
