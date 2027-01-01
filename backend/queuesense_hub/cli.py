"""CLI entrypoints for installed QueueSense Hub and Desktop packages."""

from __future__ import annotations

import argparse
import os
import socket
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

import uvicorn

from .app import RESOURCE_ROOT, create_app


def _find_port(preferred: int = 8000) -> int:
    for port in (preferred, 8010, 8080, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return int(s.getsockname()[1])
            except OSError:
                continue
    return 8000


def run_hub() -> None:
    """Start the QueueSense Multi-Lane Hub server."""
    parser = argparse.ArgumentParser(description="Run QueueSense Multi-Lane Hub Server")
    parser.add_argument("--host", default=os.getenv("QUEUESENSE_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("QUEUESENSE_PORT", "8000")))
    args = parser.parse_args()
    print(f"QueueSense Hub starting at http://{args.host}:{args.port} (Desktop UI: /desktop, Kiosk: /kiosk)")
    uvicorn.run(create_app(enable_background_loop=True), host=args.host, port=args.port)


def run_desktop() -> None:
    """Launch the native QueueSense Studio desktop window (or browser fallback)."""
    port = _find_port(int(os.getenv("QUEUESENSE_PORT", "8000")))
    app = create_app(enable_background_loop=True)
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_config=None))
    t = threading.Thread(target=server.run, daemon=True)
    t.start()

    deadline = time.monotonic() + 15.0
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1.0) as r:
                if r.status == 200:
                    break
        except Exception:
            time.sleep(0.15)

    try:
        import webview

        webview.create_window(
            title="QueueSense Studio — USB Hardware & Store Command Center",
            url=f"http://127.0.0.1:{port}/desktop",
            width=1360,
            height=880,
            min_size=(1024, 680),
            background_color="#090a12",
        )
        webview.start()
    except Exception:
        webbrowser.open(f"http://127.0.0.1:{port}/desktop")
        try:
            while t.is_alive():
                time.sleep(0.5)
        except KeyboardInterrupt:
            pass
    finally:
        server.should_exit = True
        t.join(timeout=3.0)
