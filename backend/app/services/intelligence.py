"""Transaction-intelligence application service."""

from typing import Any, Dict

from app.core.investigation_context import InvestigationContext
from app.core.pipeline import IntelligencePipeline


class IntelligenceService:
    """Build intelligence payloads without exposing pipeline details to routes."""

    def __init__(self, pipeline: IntelligencePipeline) -> None:
        self._pipeline = pipeline

    def get_transaction_context(
        self,
        tx_hash: str,
        date_from: str | None = None,
        date_to: str | None = None,
        history_days: int = 30,
    ) -> InvestigationContext:
        return self._pipeline.build(
            tx_hash,
            date_from=date_from,
            date_to=date_to,
            history_days=history_days,
        )

    def get_transaction(
        self,
        tx_hash: str,
        date_from: str | None = None,
        date_to: str | None = None,
        history_days: int = 30,
    ) -> Dict[str, Any]:
        investigation = self.get_transaction_context(
            tx_hash,
            date_from=date_from,
            date_to=date_to,
            history_days=history_days,
        )
        # Convert InvestigationContext to legacy dict for API compatibility
        return investigation.to_dict_legacy()
