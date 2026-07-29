"""Injectable facade for the configured narrative generator."""

from typing import Any, Dict

from app.config import settings
from app.core.investigation_context import InvestigationContext
from app.core.narrator import generate_narrative
from app.services.ai_context_builder import AIContextBuilder


class Narrator:
    """Generates a narrative using the current runtime AI configuration."""

    def __init__(self, ai_context_builder: AIContextBuilder | None = None) -> None:
        self._ai_context_builder = ai_context_builder or AIContextBuilder()

    @property
    def cache_ttl_seconds(self) -> int:
        return settings.narrative_cache_ttl_seconds

    async def generate(
        self,
        *,
        audience: str,
        investigation: InvestigationContext,
    ) -> Dict[str, Any]:
        ai_context = self._ai_context_builder.build(investigation)
        return await generate_narrative(
            ai_mode=settings.ai_mode,
            gemini_api_key=settings.gemini_api_key,
            audience=audience,
            ai_context=ai_context.model_dump(),
            model=settings.ai_model,
        )
