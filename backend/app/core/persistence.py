import asyncio
import json
import threading
import time
from pathlib import Path
from typing import Any, Dict, Optional

ROOT = next(
    (p for p in Path(__file__).resolve().parents if (p / "sample_data").is_dir()),
    Path(__file__).resolve().parents[3],
)
RUNTIME_FILE = ROOT / "sample_data" / "generated" / "runtime_records.json"
AUDIT_FILE = ROOT / "sample_data" / "generated" / "audit_events.jsonl"

_IN_MEMORY_NARRATIVE_CACHE: Dict[str, Dict[str, Any]] = {}

# BE-P2: Async write queue for persistence operations
# Avoids blocking the hot path with synchronous file I/O
_WRITE_QUEUE: Dict[str, Any] = {}
_WRITE_LOCK = threading.Lock()
_FLUSH_INTERVAL = 5  # seconds


def _read_runtime_file() -> Dict[str, Any]:
    """Read runtime records from disk only (does NOT touch the write queue).

    This performs no locking so it is safe to call while already holding
    ``_WRITE_LOCK``.
    """
    data = {"transactions": {}, "narratives": {}}

    if RUNTIME_FILE.exists():
        try:
            with RUNTIME_FILE.open("r", encoding="utf-8") as handle:
                data = json.load(handle)
        except Exception:
            pass

    return data


def _merge_queue_into(data: Dict[str, Any]) -> None:
    """Apply queued writes onto ``data`` in place.

    Caller MUST already hold ``_WRITE_LOCK``.
    """
    for key, value in _WRITE_QUEUE.items():
        if key.startswith("tx:"):
            tx_hash = key[3:]
            data.setdefault("transactions", {})[tx_hash] = value
        elif key.startswith("narc:"):
            narc_key = key[5:]
            data.setdefault("narratives", {})[narc_key] = value


def _load_runtime() -> Dict[str, Any]:
    """Load runtime records from file, merging queued writes.
    
    BE-P2 optimization: Also includes any pending writes in the queue.
    """
    data = _read_runtime_file()

    # Merge queued writes into memory
    with _WRITE_LOCK:
        _merge_queue_into(data)

    return data


def _save_runtime(payload: Dict[str, Any]) -> None:
    """Save runtime records to file (atomic write)."""
    RUNTIME_FILE.parent.mkdir(parents=True, exist_ok=True)
    # Use a temporary file and atomic rename to ensure atomicity
    temp_file = RUNTIME_FILE.with_suffix(".tmp")
    try:
        with temp_file.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
        temp_file.replace(RUNTIME_FILE)
    except Exception:
        if temp_file.exists():
            temp_file.unlink()
        raise


def write_audit_event(stage: str, status: str, details: Dict[str, Any]) -> None:
    AUDIT_FILE.parent.mkdir(parents=True, exist_ok=True)
    line = {
        "timestamp": int(time.time()),
        "stage": stage,
        "status": status,
        "details": details,
    }
    with AUDIT_FILE.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(line) + "\n")


def persist_transaction(lookup_hash: str, payload: Dict[str, Any]) -> None:
    """Queue a transaction for persistence (non-blocking).
    
    BE-P2 optimization: Instead of synchronous read-modify-write,
    queue the write and flush asynchronously. This removes the hot-path
    blocking I/O and makes concurrent requests faster.
    """
    # Queue the write
    with _WRITE_LOCK:
        _WRITE_QUEUE[f"tx:{lookup_hash}"] = payload
    
    # Queue audit event (append-only, no lock needed)
    write_audit_event("transaction_lookup", "success", {"lookup_hash": lookup_hash})


def _flush_writes_sync() -> None:
    """Flush queued writes to disk (synchronous).
    
    Called periodically or at shutdown to write all queued transactions to disk.
    """
    with _WRITE_LOCK:
        if not _WRITE_QUEUE:
            return
        
        # Load current data from disk WITHOUT re-acquiring _WRITE_LOCK.
        # Calling _load_runtime() here would try to acquire the same
        # non-reentrant lock a second time and self-deadlock, freezing the
        # event loop (the periodic flush runs on the loop thread).
        runtime = _read_runtime_file()
        
        # Apply queued writes (we already hold the lock)
        _merge_queue_into(runtime)
        
        # Clear queue and write
        _WRITE_QUEUE.clear()
        _save_runtime(runtime)


async def flush_writes_async() -> None:
    """Flush queued writes asynchronously.
    
    Can be called in a background task or shutdown handler.
    """
    # Run the synchronous flush in a thread to avoid blocking
    import concurrent.futures
    loop = asyncio.get_event_loop()
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        await loop.run_in_executor(executor, _flush_writes_sync)


def persist_transaction_sync(lookup_hash: str, payload: Dict[str, Any]) -> None:
    """Synchronous version: persist immediately (for backward compatibility).
    
    Use persist_transaction() instead for better performance.
    """
    runtime = _load_runtime()
    runtime.setdefault("transactions", {})[lookup_hash] = payload
    _save_runtime(runtime)
    write_audit_event("transaction_lookup", "success", {"lookup_hash": lookup_hash})


def get_cached_narrative(key: str, ttl_seconds: int) -> Optional[Dict[str, Any]]:
    record = _IN_MEMORY_NARRATIVE_CACHE.get(key)
    if not record:
        return None
    if int(time.time()) - int(record.get("cached_at", 0)) > ttl_seconds:
        return None
    return record.get("payload")


def persist_narrative(key: str, payload: Dict[str, Any]) -> None:
    """Queue a narrative for persistence (non-blocking).
    
    BE-P2 optimization: Queue the write instead of immediate persist.
    """
    _IN_MEMORY_NARRATIVE_CACHE[key] = {
        "cached_at": int(time.time()),
        "payload": payload,
    }
    
    # Queue the write
    with _WRITE_LOCK:
        _WRITE_QUEUE[f"narc:{key}"] = payload
    
    # Queue audit event
    write_audit_event("narrative_generation", "success", {"key": key})
