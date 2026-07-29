"""R-01: flag activity outside the customer's expected operating window."""

from typing import Any, Dict, Optional

from app.rules.base import RuleMetadata, RuleOutput, rule_output


class OffHoursRule:
    code = "R-01"
    stage = "base"

    def evaluate(
        self,
        transaction: Dict[str, Any],
        client: Dict[str, Any],
        history: Optional[Dict[str, Any]],
        metadata: RuleMetadata,
    ) -> Optional[RuleOutput]:
        hour = int(transaction.get("hour", 12))
        expected_start = int(client.get("expected_window_start", 9))
        expected_end = int(client.get("expected_window_end", 17))
        if hour < expected_start or hour > expected_end:
            return rule_output(
                self.code,
                metadata,
                {"hour": hour, "expected_window": [expected_start, expected_end]},
            )
        return None
