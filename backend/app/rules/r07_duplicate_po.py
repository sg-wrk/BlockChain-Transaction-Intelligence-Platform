"""R-07: flag duplicate purchase-order references in the history window."""

from typing import Any, Dict, Optional

from app.rules.base import RuleMetadata, RuleOutput, rule_output


class DuplicatePurchaseOrderRule:
    code = "R-07"
    stage = "contextual"

    def evaluate(
        self,
        transaction: Dict[str, Any],
        client: Dict[str, Any],
        history: Optional[Dict[str, Any]],
        metadata: RuleMetadata,
    ) -> Optional[RuleOutput]:
        history = history or {}
        duplicate_po_count = int(history.get("duplicate_po_count_window", 0))
        if transaction.get("duplicate_po", False) and duplicate_po_count >= 1:
            po_reference = (
                transaction.get("reference_id")
                or transaction.get("settlement_reference")
            )
            window_days = history.get("window_days")
            return rule_output(
                self.code,
                metadata,
                {
                    "prior_duplicate_po_count": duplicate_po_count,
                    "window_days": window_days,
                    "po_reference": po_reference,
                    "reference_type": transaction.get("reference_type"),
                    "detail": (
                        f"Purchase-order reference '{po_reference}' has already been "
                        f"used {duplicate_po_count} time(s) within the last "
                        f"{window_days} days. Reusing the same PO reference across "
                        "multiple settlements indicates a potential duplicate "
                        "submission or double-spend attempt."
                    ),
                },
            )
        return None
