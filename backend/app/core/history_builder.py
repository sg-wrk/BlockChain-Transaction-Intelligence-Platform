"""
HistoryBuilder service: Merges warehouse history, same-day transactions, 
and current transaction into a unified, chronologically ordered timeline.

This service is the single point of contact for the RuleEngine to access 
customer transaction history. The RuleEngine should NOT query the warehouse 
directly; it depends on HistoryBuilder for all historical data.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.core import warehouse_repo


class TransactionRecord(BaseModel):
    """A single transaction in the customer's history."""

    hash: str
    datetime: str | None = None
    hour: int | None = None
    amount: float | None = None
    client_id: str | None = None
    pattern: str | None = None
    duplicate_po: bool = False
    risk_score: int | None = None
    source: str


class HistoryBuilder:
    """
    Builds unified customer transaction history from multiple sources.

    The HistoryBuilder is responsible for:
    1. Fetching historical transactions from warehouse (before today)
    2. Fetching same-day transactions from warehouse (today only)
    3. Incorporating the current investigated transaction
    4. Merging all sources with deduplication
    5. Sorting chronologically
    6. Providing a unified, audit-ready timeline

    This abstracts away warehouse-specific queries, allowing the RuleEngine
    to focus on rule evaluation without database access.
    """

    @staticmethod
    def build(
        customer_id: str,
        investigation_timestamp: datetime | None = None,
        current_transaction: Dict[str, Any] | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
        history_days: int = 30,
    ) -> List[TransactionRecord]:
        """
        Build a unified transaction history for a customer.

        Args:
            customer_id: The customer being investigated
            investigation_timestamp: When the investigation is being performed (defaults to now)
            current_transaction: The transaction currently being investigated (if any)
            date_from: Optional explicit start date (ISO format)
            date_to: Optional explicit end date (ISO format)
            history_days: How many days of history to include

        Returns:
            Chronologically ordered list of TransactionRecords
        """
        customer_id = str(customer_id).strip()
        if not customer_id:
            return []

        investigation_ts = investigation_timestamp or datetime.now(timezone.utc)

        # Determine window bounds
        window_start, window_end = HistoryBuilder._compute_window(
            date_from, date_to, history_days, investigation_ts
        )

        # Collect transaction hashes to exclude (avoid duplication with current tx)
        exclude_hashes = HistoryBuilder._get_exclusion_set(current_transaction)

        # Fetch from all sources
        warehouse_records = warehouse_repo.get_customer_history(
            customer_id, window_start, window_end, exclude_hashes
        )
        same_day_records = HistoryBuilder._get_same_day_transactions(
            customer_id, investigation_ts, exclude_hashes
        )

        # Merge and deduplicate
        all_records = (
            HistoryBuilder._warehouse_to_records(warehouse_records, "warehouse_history")
            + HistoryBuilder._warehouse_to_records(same_day_records, "same_day")
        )

        # Add current transaction if provided
        if current_transaction:
            current_record = HistoryBuilder._current_tx_to_record(current_transaction)
            if current_record:
                all_records.append(current_record)

        # Deduplicate by hash (keeping first occurrence)
        deduplicated = {}
        for record in all_records:
            if record.hash not in deduplicated:
                deduplicated[record.hash] = record

        # Sort chronologically using datetime strings
        sorted_records = sorted(
            deduplicated.values(),
            key=lambda r: r.datetime or "",
        )

        return sorted_records

    @staticmethod
    def _compute_window(
        date_from: str | None,
        date_to: str | None,
        history_days: int,
        reference_ts: datetime,
    ) -> tuple[datetime, datetime]:
        """Compute the history window bounds."""
        def _parse_iso(value: str | None) -> datetime | None:
            if not value:
                return None
            try:
                return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            except Exception:
                return None

        end_dt = _parse_iso(date_to) or reference_ts
        start_dt = _parse_iso(date_from) or (end_dt - timedelta(days=max(history_days, 1)))
        if start_dt > end_dt:
            start_dt, end_dt = end_dt, start_dt
        return start_dt, end_dt

    @staticmethod
    def _get_exclusion_set(current_transaction: Dict[str, Any] | None) -> set:
        """Extract hashes from current transaction for exclusion during merge."""
        if not current_transaction:
            return set()
        return {
            str(current_transaction.get("hash") or ""),
            str(current_transaction.get("transaction_id") or ""),
            str(current_transaction.get("scenario_hash") or ""),
            str(current_transaction.get("onchain_hash") or ""),
            "",  # Filter out empty strings
        } - {""}

    @staticmethod
    def _get_same_day_transactions(
        customer_id: str, investigation_ts: datetime, exclude_hashes: set
    ) -> List[Dict[str, Any]]:
        """
        Fetch same-day transactions from warehouse.

        Same-day transactions are those that occurred earlier on the day
        of the investigation.
        """
        # Compute today's bounds
        today_start = investigation_ts.replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start.replace(hour=23, minute=59, second=59, microsecond=999999)

        # Only include transactions that occurred before the investigation timestamp
        same_day_end = min(investigation_ts, today_end)

        if today_start >= same_day_end:
            return []

        return warehouse_repo.get_customer_history(
            customer_id, today_start, same_day_end, exclude_hashes
        )

    @staticmethod
    def _warehouse_to_records(
        warehouse_rows: List[Dict[str, Any]], source: str
    ) -> List[TransactionRecord]:
        """Convert warehouse rows to TransactionRecords."""
        records = []
        for row in warehouse_rows:
            try:
                # Warehouse rows carry the timestamp under "event_time" (a
                # datetime object from Postgres, or a datetime from the file
                # fallback). Normalise it to an ISO string so the record lands
                # correctly in the history window / date filters. Falling back
                # to "datetime" keeps older callers working.
                raw_dt = row.get("event_time")
                if raw_dt is None:
                    raw_dt = row.get("datetime")
                dt_value = raw_dt.isoformat() if isinstance(raw_dt, datetime) else raw_dt
                record = TransactionRecord(
                    hash=str(row.get("hash") or row.get("transaction_id") or "unknown"),
                    datetime=dt_value,
                    hour=row.get("hour"),
                    amount=row.get("amount"),
                    client_id=row.get("client_id"),
                    pattern=row.get("pattern"),
                    duplicate_po=bool(row.get("duplicate_po", False)),
                    risk_score=row.get("risk_score"),
                    source=source,
                )
                records.append(record)
            except Exception:
                # Skip malformed records silently
                pass

        return records

    @staticmethod
    def _current_tx_to_record(current_transaction: Dict[str, Any]) -> TransactionRecord | None:
        """Convert the current investigated transaction to a TransactionRecord."""
        try:
            record = TransactionRecord(
                hash=str(current_transaction.get("hash") or current_transaction.get("transaction_id") or ""),
                datetime=current_transaction.get("datetime"),
                hour=current_transaction.get("hour"),
                amount=current_transaction.get("amount"),
                client_id=current_transaction.get("client_id"),
                pattern=current_transaction.get("pattern"),
                duplicate_po=bool(current_transaction.get("duplicate_po", False)),
                risk_score=None,  # Current tx not yet evaluated
                source="current",
            )
            return record
        except Exception:
            return None
