from typing import Annotated, Any, Dict, List
import asyncio
import logging
from time import perf_counter

from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.core import db
from app.core.persistence import _flush_writes_sync
from app.core.fabric_adapter import FabricAdapter
from app.models.schemas import NarrativeRequest
from app.services.application import ApplicationService
from app.services.dependencies import get_application_service, get_fabric_adapter

app = FastAPI(title="BlockVision API", version="0.1.0")
INVESTIGATION_TIMEOUT_SECONDS = 60
logger = logging.getLogger("uvicorn.error")


def _allowed_origins() -> List[str]:
    return settings.allowed_origins_list


app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins(),
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.on_event("startup")
def _startup() -> None:
    app.state.warehouse = db.run_migrations()

    # Log AI provider selection at startup so operators can see, from the logs
    # alone, which model/provider is active and whether it is usable.
    ai_config = settings.get_ai_config()
    logger.info(
        "ai.init provider=%s model=%s mode=%s enabled=%s status=%s api_key_present=%s",
        ai_config["provider"],
        ai_config["model"],
        ai_config["mode"],
        ai_config["enabled"],
        ai_config["status"],
        bool(settings.gemini_api_key),
    )

    # BE-P2: Start background flush task for async persistence writes
    asyncio.create_task(_periodic_flush())


@app.on_event("shutdown")
def _shutdown() -> None:
    # BE-P2: Flush any pending writes on shutdown
    _flush_writes_sync()


async def _periodic_flush() -> None:
    """Periodically flush queued persistence writes to disk.
    
    BE-P2 optimization: Prevents hot-path blocking while ensuring
    writes are persisted within a reasonable time window.
    """
    while True:
        try:
            await asyncio.sleep(5)  # Flush every 5 seconds
            _flush_writes_sync()
        except Exception:
            # Silently fail; persistence is best-effort
            pass


@app.get("/api/health")
def health(service: Annotated[ApplicationService, Depends(get_application_service)]) -> Dict[str, Any]:
    return service.health(getattr(app.state, "warehouse", {"status": "pending"}))


@app.get("/api/ai-status")
def ai_status() -> Dict[str, Any]:
    """Get current AI provider configuration and status."""
    config = settings.get_ai_config()
    logger.info(
        "ai.status_query provider=%s model=%s enabled=%s status=%s",
        config["provider"],
        config["model"],
        config["enabled"],
        config["status"],
    )
    return {
        "provider": config["provider"],
        "model": config["model"],
        "enabled": config["enabled"],
        "status": config["status"],
        "mode": config["mode"],
    }


@app.post("/api/ai/toggle")
def ai_toggle(enabled: bool) -> Dict[str, Any]:
    """Enable/disable Gemini usage at runtime for test-cost control."""
    settings.ai_mode = "gemini_flash" if enabled else "off"
    config = settings.get_ai_config()
    logger.info(
        "ai.toggle enabled=%s mode=%s model=%s status=%s",
        config["enabled"],
        config["mode"],
        config["model"],
        config["status"],
    )
    return {
        "provider": config["provider"],
        "model": config["model"],
        "enabled": config["enabled"],
        "status": config["status"],
        "mode": config["mode"],
    }

@app.post("/api/ingest")
def ingest(service: Annotated[ApplicationService, Depends(get_application_service)]) -> Dict[str, Any]:
    return service.ingest()



@app.get("/api/transactions/{tx_hash}")
def transaction_lookup(
    tx_hash: str, service: Annotated[ApplicationService, Depends(get_application_service)]
) -> Dict[str, Any]:
    return service.transaction(tx_hash)


@app.post("/api/narratives")
async def narratives(
    payload: NarrativeRequest, service: Annotated[ApplicationService, Depends(get_application_service)]
) -> Dict[str, Any]:
    return await service.narrative(payload.tx_hash, payload.audience)


@app.post("/api/investigations/{tx_hash}")
async def investigation(
    tx_hash: str,
    service: Annotated[ApplicationService, Depends(get_application_service)],
    audience: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    history_days: int = 30,
) -> Dict[str, Any]:
    """Get complete investigation context with optional narrative.
    
    Returns the full InvestigationContext including:
    - Transaction details
    - Customer details
    - Four independent risk assessments
    - Historical transactions
    - Triggered rules with evidence
    - Recommendations (per-audience)
    - Timeline
    - Optional AI narrative (if audience specified)
    
    This is the primary investigation endpoint for the dashboard.
    """
    start = perf_counter()
    logger.info(
        "investigation.request start tx_hash=%s audience=%s history_days=%s date_from=%s date_to=%s timeout_seconds=%s",
        tx_hash,
        audience,
        history_days,
        date_from,
        date_to,
        INVESTIGATION_TIMEOUT_SECONDS,
    )
    try:
        return await asyncio.wait_for(
            service.investigation(
                tx_hash,
                audience=audience,
                date_from=date_from,
                date_to=date_to,
                history_days=history_days,
            ),
            timeout=INVESTIGATION_TIMEOUT_SECONDS,
        )
    except TimeoutError as exc:
        elapsed = perf_counter() - start
        logger.error(
            "investigation.request timeout tx_hash=%s audience=%s elapsed=%.3fs",
            tx_hash,
            audience,
            elapsed,
        )
        raise HTTPException(
            status_code=504,
            detail=(
                f"Investigation timed out after {INVESTIGATION_TIMEOUT_SECONDS} seconds. "
                "Try again or narrow the search scope."
            ),
        ) from exc
    finally:
        elapsed = perf_counter() - start
        logger.info(
            "investigation.request end tx_hash=%s audience=%s elapsed=%.3fs",
            tx_hash,
            audience,
            elapsed,
        )


@app.get("/api/anomalies")
def anomalies(service: Annotated[ApplicationService, Depends(get_application_service)]) -> Dict[str, List[Dict[str, Any]]]:
    return service.anomalies()


@app.get("/api/fabric/status")
def fabric_status(adapter: Annotated[FabricAdapter, Depends(get_fabric_adapter)]) -> Dict[str, Any]:
    """Report the current DLT source toggle and (when enabled) gateway health."""
    return {
        "enabled": adapter.enabled,
        "gateway_url": adapter.gateway_url,
        "timeout_seconds": adapter.timeout,
        "source": "hyperledger_fabric" if adapter.enabled else "seed_fallback",
        "health": adapter.health(),
    }


@app.post("/api/fabric/toggle")
def fabric_toggle(
    adapter: Annotated[FabricAdapter, Depends(get_fabric_adapter)],
    enabled: bool,
) -> Dict[str, Any]:
    """Switch the DLT source between live Hyperledger Fabric and seed fallback."""
    adapter.enabled = enabled
    return {
        "enabled": adapter.enabled,
        "gateway_url": adapter.gateway_url,
        "timeout_seconds": adapter.timeout,
        "source": "hyperledger_fabric" if adapter.enabled else "seed_fallback",
        "health": adapter.health(),
    }


@app.get("/api/audience-profiles")
def audience_profiles(service: Annotated[ApplicationService, Depends(get_application_service)]) -> Dict[str, Any]:
    return service.audience_profiles()


@app.get("/api/reports/{client_id}")
def report(
    client_id: str,
    service: Annotated[ApplicationService, Depends(get_application_service)],
    days: int = 30,
    audience: str | None = None,
) -> Dict[str, Any]:
    return service.report(client_id, days, audience=audience)


@app.post("/api/customers/{client_id}/period-narrative")
async def customer_period_narrative(
    client_id: str,
    service: Annotated[ApplicationService, Depends(get_application_service)],
    range: str = "last_30",
    audience: str | None = None,
) -> Dict[str, Any]:
    """Gemini-only customer behaviour narrative for a preset date range.

    Used by the Transactions tab "Generate AI Narrative" button. Returns the
    combined Overall Investigation Risk for the range plus (when AI is on) an
    audience-specific behaviour narrative.
    """
    allowed = {"today", "last_7", "last_30", "last_90"}
    if range not in allowed:
        raise HTTPException(status_code=422, detail=f"range must be one of {sorted(allowed)}")
    return await service.customer_period_narrative(client_id, range, audience=audience)


@app.get("/api/reports/{client_id}/pdf")
def report_pdf(
    client_id: str,
    service: Annotated[ApplicationService, Depends(get_application_service)],
    days: int = 30,
    audience: str | None = None,
) -> Response:
    # The 30-day regulatory audit report is a formal submission artefact and is
    # restricted to the FCA examiner audience. Other periods remain available to
    # all roles for operational review.
    from app.core.audience_profiles import normalize_audience

    if days >= 30 and normalize_audience(audience) != "fca_examiner":
        raise HTTPException(
            status_code=403,
            detail="The 30-day regulatory audit report is restricted to the FCA examiner audience.",
        )
    pdf_bytes = service.report_pdf(client_id, days, audience=audience)
    filename = f"bti-report-{client_id}-{days}d.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
