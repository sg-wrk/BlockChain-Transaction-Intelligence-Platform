"""R-03: flag cycling activity supported by the history window."""

from typing import Any, Dict, Optional

from app.rules.base import RuleMetadata, RuleOutput, rule_output


class MultiTransactionCyclingRule:
    code = "R-03"
    stage = "contextual"

    def evaluate(
        self,
        transaction: Dict[str, Any],
        client: Dict[str, Any],
        history: Optional[Dict[str, Any]],
        metadata: RuleMetadata,
    ) -> Optional[RuleOutput]:
        history = history or {}
        tx_count = int(history.get("tx_count_window", 0))
        cycling_count = int(history.get("cycling_count_window", 0))

        # Prefer the explicit cycling signal when available. Keep the original
        # tx-count threshold as a compatibility fallback for older history
        # contexts that do not provide cycling_count_window.
        has_cycling_support = cycling_count >= 1 or tx_count >= 3

        if transaction.get("pattern") == "cycling" and has_cycling_support:
            return rule_output(
                self.code,
                metadata,
                {
                    "window_tx_count": tx_count,
                    "window_cycling_count": cycling_count,
                    "window_days": history.get("window_days"),
                },
            )
        return None
