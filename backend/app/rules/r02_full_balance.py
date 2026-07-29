"""R-02: flag a transaction that withdraws nearly all available balance."""

from typing import Any, Dict, Optional

from app.rules.base import RuleMetadata, RuleOutput, rule_output


class FullBalanceWithdrawalRule:
    code = "R-02"
    stage = "base"

    def evaluate(
        self,
        transaction: Dict[str, Any],
        client: Dict[str, Any],
        history: Optional[Dict[str, Any]],
        metadata: RuleMetadata,
    ) -> Optional[RuleOutput]:
        amount = float(transaction.get("amount", 0))
        balance = float(client.get("balance", 1))
        if balance > 0 and amount >= 0.98 * balance:
            return rule_output(
                self.code,
                metadata,
                {"amount": amount, "balance": balance, "threshold": round(0.98 * balance, 2)},
            )
        return None
