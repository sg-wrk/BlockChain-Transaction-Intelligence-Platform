"""Cross-platform backend launcher.

On Windows, Python's default asyncio event loop is the ProactorEventLoop.
Under uvicorn it can stop accepting new TCP connections after handling a few
requests (the accept loop stalls), which makes the API appear to hang on the
second and subsequent searches until the client times out (~60s). Forcing the
SelectorEventLoop before uvicorn starts avoids that stall and is stable for the
local/dev workload. On non-Windows platforms this is a no-op.

Run it from the repository root or the backend directory:

    python backend/run.py
"""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

# Ensure ``app`` is importable regardless of the current working directory.
BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import uvicorn


def main() -> None:
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    uvicorn.run(
        "app.main:app",
        host=os.getenv("BACKEND_HOST", "127.0.0.1"),
        port=int(os.getenv("BACKEND_PORT", "8000")),
        log_level=os.getenv("BACKEND_LOG_LEVEL", "info"),
    )


if __name__ == "__main__":
    main()
