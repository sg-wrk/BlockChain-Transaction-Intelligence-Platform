"""PostgreSQL connection + migration helper.

Graceful by design: if psycopg2 is missing or the database is unreachable,
`is_enabled()` returns False and callers fall back to file-based persistence,
so the demo never crashes when Postgres is down.
"""

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional

from app.config import settings


def _find_migrations_dir() -> Optional[Path]:
    here = Path(__file__).resolve()
    for parent in here.parents:
        candidate = parent / "infrastructure" / "db" / "migrations"
        if candidate.exists():
            return candidate
    return None


MIGRATIONS_DIR = _find_migrations_dir()

_DATABASE_URL = settings.database_url
_WAREHOUSE_MODE = settings.warehouse_mode

_psycopg2 = None
_import_ok = False

try:
    import psycopg2  # type: ignore
    import psycopg2.extras  # type: ignore

    _psycopg2 = psycopg2
    _import_ok = True
except Exception:
    _psycopg2 = None
    _import_ok = False

_connection_ok: Optional[bool] = None


def warehouse_mode() -> str:
    return _WAREHOUSE_MODE


def _probe_connection() -> bool:
    if not _import_ok or _psycopg2 is None:
        return False
    try:
        conn = _psycopg2.connect(_DATABASE_URL, connect_timeout=3)
        conn.close()
        return True
    except Exception:
        return False


def is_enabled() -> bool:
    """True only when Postgres mode is selected AND the DB is reachable."""
    global _connection_ok
    if _WAREHOUSE_MODE != "postgres":
        return False
    if _connection_ok is None:
        _connection_ok = _probe_connection()
    return _connection_ok


@contextmanager
def get_connection() -> Iterator["psycopg2.extensions.connection"]:  # type: ignore
    if not _import_ok or _psycopg2 is None:
        raise RuntimeError("psycopg2 is not installed")
    conn = _psycopg2.connect(_DATABASE_URL, connect_timeout=5)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def dict_cursor(conn):  # type: ignore
    return conn.cursor(cursor_factory=_psycopg2.extras.RealDictCursor)


def run_migrations() -> dict:
    """Apply SQL migration files idempotently. Returns a status summary."""
    global _connection_ok
    if _WAREHOUSE_MODE != "postgres":
        return {"status": "skipped", "reason": f"WAREHOUSE_MODE={_WAREHOUSE_MODE}"}
    if not _import_ok:
        return {"status": "skipped", "reason": "psycopg2 not installed"}
    if MIGRATIONS_DIR is None or not MIGRATIONS_DIR.exists():
        return {"status": "skipped", "reason": "no migrations directory"}
    files = sorted(MIGRATIONS_DIR.glob("*.sql"))
    if not files:
        return {"status": "skipped", "reason": "no migration files"}

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                for path in files:
                    cur.execute(path.read_text(encoding="utf-8"))
        _connection_ok = True
        return {"status": "applied", "files": [p.name for p in files]}
    except Exception as exc:  # pragma: no cover - depends on live DB
        _connection_ok = False
        return {"status": "failed", "reason": str(exc)}
