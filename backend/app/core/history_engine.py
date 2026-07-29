from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from app.core import warehouse_repo


def _parse_iso(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except Exception:
        return None


def _window_bounds(date_from: Optional[str], date_to: Optional[str], history_days: int) -> tuple[datetime, datetime]:
    end_dt = _parse_iso(date_to) or datetime.now(timezone.utc)
    start_dt = _parse_iso(date_from) or (end_dt - timedelta(days=max(history_days, 1)))
    if start_dt > end_dt:
        start_dt, end_dt = end_dt, start_dt
    return start_dt, end_dt


def _expected_window_violation_ratio(rows: List[Dict[str, Any]], expected_start: int, expected_end: int) -> float:
    if not rows:
        return 0.0
    violations = 0
    for row in rows:
        hour = int(row.get("hour", 12))
        if hour < expected_start or hour > expected_end:
            violations += 1
    return round(violations / max(len(rows), 1), 4)


def build_history_context(
    current_tx: Dict[str, Any],
    client: Dict[str, Any],
    date_from: Optional[str],
    date_to: Optional[str],
    history_days: int,
) -> Dict[str, Any]:
    client_id = str(current_tx.get("client_id") or "")
    if not client_id:
        return {
            "window_days": history_days,
            "tx_count_window": 0,
            "history_found": False,
            "source": "none",
        }

    exclude_hashes = {
        str(current_tx.get("hash") or ""),
        str(current_tx.get("transaction_id") or ""),
        str(current_tx.get("scenario_hash") or ""),
        str(current_tx.get("onchain_hash") or ""),
    }

    start_dt, end_dt = _window_bounds(date_from, date_to, history_days)
    in_window = warehouse_repo.get_customer_history(client_id, start_dt, end_dt, exclude_hashes)

    ledger = warehouse_repo.get_ledger(client_id)
    off_chain = float(ledger.get("off_chain_total", 0) or 0)
    on_chain = float(ledger.get("on_chain_total", 0) or 0)
    ledger_delta = round(off_chain - on_chain, 2)

    expected_start = int(client.get("expected_window_start", 9) or 9)
    expected_end = int(client.get("expected_window_end", 17) or 17)

    tx_count = len(in_window)
    amount_sum = sum(float(item.get("amount", 0) or 0) for item in in_window)
    avg_amount = round(amount_sum / tx_count, 2) if tx_count else 0.0
    prior_alerts = sum(1 for item in in_window if int(item.get("risk_score", 0) or 0) >= 40)

    source = "postgres" if warehouse_repo.db.is_enabled() else "sample_seed"

    return {
        "history_found": tx_count > 0,
        "source": source,
        "window_start": start_dt.isoformat(),
        "window_end": end_dt.isoformat(),
        "window_days": max(history_days, 1),
        "tx_count_window": tx_count,
        "total_amount_window": round(amount_sum, 2),
        "avg_amount_window": avg_amount,
        "off_hours_ratio_window": _expected_window_violation_ratio(in_window, expected_start, expected_end),
        "duplicate_po_count_window": sum(1 for item in in_window if item.get("duplicate_po")),
        "cycling_count_window": sum(1 for item in in_window if item.get("pattern") == "cycling"),
        "recon_break_count_window": sum(1 for item in in_window if item.get("pattern") == "recon_break"),
        "prior_alerts_window": prior_alerts,
        "ledger_recon_delta": ledger_delta,
    }
