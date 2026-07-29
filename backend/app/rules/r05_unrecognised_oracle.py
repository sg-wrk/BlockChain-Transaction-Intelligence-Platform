"""R-05: flag transactions tied to an unknown oracle."""

from typing import Any, Dict, Optional

from app.rules.base import RuleMetadata, RuleOutput, rule_output


class UnrecognisedOracleRule:
    code = "R-05"
    stage = "base"

    def evaluate(
        self,
        transaction: Dict[str, Any],
        client: Dict[str, Any],
        history: Optional[Dict[str, Any]],
        metadata: RuleMetadata,
    ) -> Optional[RuleOutput]:
        if transaction.get("oracle_status") == "unknown":
            return rule_output(
                self.code,
                metadata,
                {"oracle_status": transaction.get("oracle_status")},
            )
        return None
