"""Narrative generation and cache coordination."""

from typing import Dict, Tuple
import logging
from time import perf_counter

from app.config import settings
from app.core.audience_profiles import normalize_audience
from app.core.cache_store import NarrativeCache
from app.core.investigation_context import InvestigationContext
from app.core.narrator import generate_narrative
from app.core.persistence import persist_narrative
from app.services.ai_context_builder import AIContextBuilder


class NarrativeService:
    """Create narratives, using the configured cache when possible."""

    def __init__(self, cache: NarrativeCache, ai_context_builder: AIContextBuilder | None = None) -> None:
        self._cache = cache
        self._ai_context_builder = ai_context_builder or AIContextBuilder()

    @property
    def cache_ttl_seconds(self) -> int:
        return settings.narrative_cache_ttl_seconds

    async def get_or_create(
        self,
        tx_hash: str,
        audience: str,
        investigation: InvestigationContext,
    ) -> Tuple[Dict, bool]:
        logger = logging.getLogger("uvicorn.error")
        start = perf_counter()
        audience_key = normalize_audience(audience)
        # Version cache keys so revised narrative formatting/behaviour can be
        # rolled out immediately without waiting for old entries to expire.
        cache_key = f"v2:{tx_hash}:{audience_key}"
        cached_narrative = self._cache.get(cache_key)
        if cached_narrative:
            ai_enabled = settings.get_ai_config().get("enabled", False)
            cached_mode = cached_narrative.get("mode")

            # If AI is now enabled but cache still contains a deterministic
            # fallback from an earlier AI-off run, refresh it immediately.
            # Also refresh the inverse case to avoid serving old AI text when
            # operators intentionally turned AI off.
            stale_for_current_mode = (
                (ai_enabled and cached_mode == "template_fallback")
                or ((not ai_enabled) and cached_mode == "gemini_flash")
            )
            if not stale_for_current_mode:
                logger.info("narrative.cache_hit tx_hash=%s audience=%s elapsed=%.3fs", tx_hash, audience_key, perf_counter() - start)
                return cached_narrative, True

            logger.info(
                "narrative.cache_stale tx_hash=%s audience=%s cached_mode=%s ai_enabled=%s",
                tx_hash,
                audience_key,
                cached_mode,
                ai_enabled,
            )

        logger.info("narrative.cache_miss tx_hash=%s audience=%s", tx_hash, audience_key)
        ai_context = self._ai_context_builder.build(investigation, audience_key)
        narrative = await generate_narrative(
            ai_mode=settings.ai_mode,
            gemini_api_key=settings.gemini_api_key,
            audience=audience_key,
            ai_context=ai_context.model_dump(),
            model=settings.ai_model,
        )
        # Do not cache a failed AI generation: caching an error would pin the
        # failure for the whole TTL and prevent a later retry from succeeding
        # once the provider is reachable again.
        if narrative.get("mode") == "error":
            logger.warning(
                "narrative.error tx_hash=%s audience=%s reason=%s elapsed=%.3fs",
                tx_hash,
                audience_key,
                narrative.get("fallback_reason"),
                perf_counter() - start,
            )
            return narrative, False

        self._cache.set(
            cache_key,
            narrative,
            self.cache_ttl_seconds,
        )
        persist_narrative(cache_key, narrative)
        logger.info(
            "narrative.generated tx_hash=%s audience=%s mode=%s elapsed=%.3fs",
            tx_hash,
            audience_key,
            narrative.get("mode"),
            perf_counter() - start,
        )
        return narrative, False
