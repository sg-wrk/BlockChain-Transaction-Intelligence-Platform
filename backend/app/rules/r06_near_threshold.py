"""R-06: flag a deposit close to the customer's daily limit."""

from typing import Any, Dict, Optional

from app.rules.base import RuleMetadata, RuleOutput, rule_output


class NearThresholdDepositRule:
    code = "R-06"
    stage = "base"

    def evaluate(
        self,
        transaction: Dict[str, Any],
        client: Dict[str, Any],
        history: Optional[Dict[str, Any]],
        metadata: RuleMetadata,
    ) -> Optional[RuleOutput]:
        amount = float(transaction.get("amount", 0))
        daily_limit = float(client.get("daily_limit", 1))
        if daily_limit > 0 and amount > 0.95 * daily_limit:
            return rule_output(
                self.code,
                metadata,
                {
                    "amount": amount,
                    "daily_limit": daily_limit,
                    "threshold": round(0.95 * daily_limit, 2),
                },
            )
        return None
