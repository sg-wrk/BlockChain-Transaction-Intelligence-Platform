"""FastAPI dependency providers for singleton application services."""

from functools import lru_cache, partial
from typing import Annotated, Callable, Dict, Any

from fastapi import Depends

from app.core.cache_store import NarrativeCache
from app.core.enricher import Enricher
from app.core.fabric_adapter import FabricAdapter
from app.core.pipeline import IntelligencePipeline
from app.core.rule_engine import RuleEngine
from app.scripts.ingest_warehouse import ingest as run_ingest_warehouse
from app.services.application import ApplicationService
from app.services.intelligence import IntelligenceService
from app.services.narrative import NarrativeService


@lru_cache
def get_fabric_adapter() -> FabricAdapter:
    return FabricAdapter()


@lru_cache
def get_rule_engine() -> RuleEngine:
    return RuleEngine()


@lru_cache
def get_narrative_cache() -> NarrativeCache:
    return NarrativeCache()


@lru_cache
def get_enricher() -> Enricher:
    return Enricher()


@lru_cache
def get_intelligence_pipeline(
    adapter: Annotated[FabricAdapter, Depends(get_fabric_adapter)],
    enricher: Annotated[Enricher, Depends(get_enricher)],
    rule_engine: Annotated[RuleEngine, Depends(get_rule_engine)],
) -> IntelligencePipeline:
    return IntelligencePipeline(adapter, enricher, rule_engine)


@lru_cache
def get_intelligence_service(
    pipeline: Annotated[IntelligencePipeline, Depends(get_intelligence_pipeline)],
) -> IntelligenceService:
    return IntelligenceService(pipeline)


@lru_cache
def get_narrative_service(
    cache: Annotated[NarrativeCache, Depends(get_narrative_cache)],
) -> NarrativeService:
    return NarrativeService(cache)


@lru_cache
def get_ingest_warehouse(
    adapter: Annotated[FabricAdapter, Depends(get_fabric_adapter)],
    enricher: Annotated[Enricher, Depends(get_enricher)],
    rule_engine: Annotated[RuleEngine, Depends(get_rule_engine)],
) -> Callable[[], Dict[str, Any]]:
    return partial(
        run_ingest_warehouse,
        adapter=adapter,
        enricher=enricher,
        rule_engine=rule_engine,
    )


@lru_cache
def get_application_service(
    intelligence: Annotated[IntelligenceService, Depends(get_intelligence_service)],
    narratives: Annotated[NarrativeService, Depends(get_narrative_service)],
    adapter: Annotated[FabricAdapter, Depends(get_fabric_adapter)],
    ingest_warehouse: Annotated[Callable[[], Dict[str, Any]], Depends(get_ingest_warehouse)],
) -> ApplicationService:
    return ApplicationService(
        intelligence=intelligence,
        narratives=narratives,
        adapter=adapter,
        ingest_warehouse=ingest_warehouse,
    )
