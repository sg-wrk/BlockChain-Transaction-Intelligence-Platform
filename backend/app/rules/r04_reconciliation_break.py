"""R-04: flag a repeated reconciliation-break pattern."""

from typing import Any, Dict, Optional

from app.rules.base import RuleMetadata, RuleOutput, rule_output


class ReconciliationBreakRule:
    code = "R-04"
    stage = "contextual"

    def evaluate(
        self,
        transaction: Dict[str, Any],
        client: Dict[str, Any],
        history: Optional[Dict[str, Any]],
        metadata: RuleMetadata,
    ) -> Optional[RuleOutput]:
        history = history or {}
        recon_break_count = int(history.get("recon_break_count_window", 0))
        if transaction.get("pattern") == "recon_break" and recon_break_count >= 1:
            return rule_output(
                self.code,
                metadata,
                {
                    "prior_recon_break_count": recon_break_count,
                    "ledger_recon_delta": history.get("ledger_recon_delta"),
                },
            )
        return None
