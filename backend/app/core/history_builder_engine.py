"""
Enhanced history context builder that uses HistoryBuilder service.

This module bridges the gap between the old history_engine API 
and the new HistoryBuilder service, enabling:
1. Warehouse historical transactions (loaded daily)
2. Same-day transactions (incremental, post-warehouse-snapshot)
3. Current transaction being investigated
4. Unified, deduplicated, chronologically-ordered timeline
"""

from datetime import datetime, timezone
from typing import Any, Dict, List

from .history_builder import HistoryBuilder, TransactionRecord


def build_merged_transaction_history(
    customer_id: str,
    current_tx: Dict[str, Any],
    investigation_timestamp: datetime | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    history_days: int = 30,
) -> List[TransactionRecord]:
    """
    Build a unified customer transaction history from multiple sources.

    This is the improved history generation that replaces the scattered
    queries in the old approach:

    OLD:
    - RuleEngine queries warehouse directly
    - Missing same-day transactions
    - Manual deduplication
    - Unclear data sources

    NEW:
    - HistoryBuilder handles all composition
    - Includes warehouse + same-day + current
    - Automatic deduplication
    - Clear source attribution

    Args:
        customer_id: Customer identifier
        current_tx: The transaction being investigated
        investigation_timestamp: When the investigation is performed (defaults to now)
        date_from: Optional explicit history start date (ISO format)
        date_to: Optional explicit history end date (ISO format)
        history_days: Number of days of history to include

    Returns:
        List[TransactionRecord]: Unified, deduplicated, chronologically-ordered history
    """
    customer_id = str(current_tx.get("client_id") or customer_id or "").strip()
    if not customer_id:
        return []

    investigation_ts = investigation_timestamp or datetime.now(timezone.utc)

    # Use HistoryBuilder to merge all sources
    merged_history = HistoryBuilder.build(
        customer_id=customer_id,
        investigation_timestamp=investigation_ts,
        current_transaction=current_tx,
        date_from=date_from,
        date_to=date_to,
        history_days=history_days,
    )

    return merged_history


def build_history_context_from_records(
    records: List[TransactionRecord],
    current_tx: Dict[str, Any],
    client: Dict[str, Any],
    history_days: int = 30,
) -> Dict[str, Any]:
    """
    Convert merged transaction records into the legacy history_context dict format.

    This maintains backward compatibility with code that expects the old
    history_context dict structure (used by RuleEngine, etc.).

    Args:
        records: Merged transaction records from HistoryBuilder
        current_tx: Current transaction being investigated
        client: Client/customer profile data

    Returns:
        Dict with legacy history_context keys for RuleEngine compatibility
    """
    expected_start = int(client.get("expected_window_start", 9) or 9)
    expected_end = int(client.get("expected_window_end", 17) or 17)

    tx_count = len(records)
    amount_sum = sum(float(r.amount or 0) for r in records)
    avg_amount = round(amount_sum / tx_count, 2) if tx_count else 0.0
    prior_alerts = sum(1 for r in records if int(r.risk_score or 0) >= 40)

    # Count patterns in history
    cycling_count = sum(1 for r in records if r.pattern == "cycling")
    recon_break_count = sum(1 for r in records if r.pattern == "recon_break")
    duplicate_po_count = sum(1 for r in records if r.duplicate_po)
    off_hours_violations = sum(1 for r in records if r.hour is not None and (r.hour < expected_start or r.hour > expected_end))
    off_hours_ratio = round(off_hours_violations / max(tx_count, 1), 4)

    # Get date range from records
    datetimes = [r.datetime for r in records if r.datetime]
    window_start = min(datetimes) if datetimes else None
    window_end = max(datetimes) if datetimes else None

    # Determine source based on records
    sources = {r.source for r in records}
    if "warehouse_history" in sources or "same_day" in sources:
        source = "warehouse_merged"
    else:
        source = "current_only"

    # Get ledger data (import here to avoid circular dependency)
    from . import warehouse_repo

    ledger = warehouse_repo.get_ledger(current_tx.get("client_id") or "")
    off_chain = float(ledger.get("off_chain_total", 0) or 0)
    on_chain = float(ledger.get("on_chain_total", 0) or 0)
    ledger_delta = round(off_chain - on_chain, 2)

    return {
        "history_found": tx_count > 0,
        "source": source,
        "window_start": window_start,
        "window_end": window_end,
        "window_days": history_days,
        "tx_count_window": tx_count,
        "total_amount_window": round(amount_sum, 2),
        "avg_amount_window": avg_amount,
        "off_hours_ratio_window": off_hours_ratio,
        "duplicate_po_count_window": duplicate_po_count,
        "cycling_count_window": cycling_count,
        "recon_break_count_window": recon_break_count,
        "prior_alerts_window": prior_alerts,
        "ledger_recon_delta": ledger_delta,
        # Additional fields for transparency
        "merged_sources": list(sources),
        "total_records": tx_count,
    }
