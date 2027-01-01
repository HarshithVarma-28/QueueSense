"""One-command launcher for the QueueSense Multi-Lane Hub & Live Dashboard."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import uvicorn

ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Ensure uvicorn reloader subprocesses also resolve queuesense_hub
existing_pp = os.environ.get("PYTHONPATH", "")
os.environ["PYTHONPATH"] = (
    f"{BACKEND_DIR}{os.pathsep}{existing_pp}" if existing_pp else str(BACKEND_DIR)
)


def main() -> None:
    host = os.getenv("QUEUESENSE_HOST", "127.0.0.1")
    port = int(os.getenv("QUEUESENSE_PORT", "8000"))
    print(f"Starting QueueSense Hub at http://{host}:{port} (Kiosk: http://{host}:{port}/kiosk)")
    uvicorn.run(
        "queuesense_hub.app:app",
        host=host,
        port=port,
        reload=False,
    )


if __name__ == "__main__":
    main()
