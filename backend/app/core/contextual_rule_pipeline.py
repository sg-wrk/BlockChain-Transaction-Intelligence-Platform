from datetime import datetime, timezone
from typing import Any, Dict, List

from app.core.investigation_context import ContextualPipelineResult
from app.core.rule_engine import RuleEngine


class ContextualRulePipeline:
    """Executes contextual (history-based) rules given decoded data and history context."""

    def __init__(self, rule_engine: RuleEngine | None = None) -> None:
        self._rule_engine = rule_engine or RuleEngine()

    def execute(
        self,
        decoded: Dict[str, Any],
        history_context: Dict[str, Any],
        history_check_applied: bool,
    ) -> ContextualPipelineResult:
        if not history_check_applied:
            skipped_trace = [
                {
                    **rule_meta,
                    "status": "SKIPPED",
                    "score": 0,
                    "severity": "N/A",
                    "triggered": False,
                }
                for rule_meta in self._rule_engine.describe_rules("contextual")
            ]
            return ContextualPipelineResult(
                triggered_rules=[],
                evidence=[],
                behaviour_score=self._rule_engine.calculate_behaviour_risk([], history_context),
                timeline_updates=[
                    {
                        "event": "contextual_rules_skipped",
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "details": {
                            "reason": "history_check_not_applied",
                            "history_found": bool(history_context.get("history_found", False)),
                        },
                    }
                ],
                rule_execution_trace=skipped_trace,
            )

        triggered_rules, contextual_trace = self._rule_engine.evaluate_contextual_rules_with_trace(decoded, history_context)
        behaviour_score = self._rule_engine.calculate_behaviour_risk(triggered_rules, history_context)

        evidence: List[Dict[str, Any]] = []
        for rule in triggered_rules:
            rule_evidence = rule.get("evidence", {}) or {}
            for field, value in rule_evidence.items():
                evidence.append(
                    {
                        "rule_code": rule.get("code", "R-??"),
                        "field": field,
                        "observed_value": value,
                    }
                )

        timeline_updates = [
            {
                "event": "contextual_rules_executed",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "details": {
                    "triggered_count": len(triggered_rules),
                    "history_window_days": int(history_context.get("window_days", 0) or 0),
                    "history_tx_count": int(history_context.get("tx_count_window", 0) or 0),
                    "source": history_context.get("source", "unknown"),
                },
            }
        ]

        return ContextualPipelineResult(
            triggered_rules=triggered_rules,
            evidence=evidence,
            behaviour_score=behaviour_score,
            timeline_updates=timeline_updates,
            rule_execution_trace=contextual_trace,
        )
