"""QueueSense Studio — Native Windows Desktop Application Entrypoint."""

from __future__ import annotations

import argparse
import multiprocessing
import os
import socket
import sys
import threading
import time
import urllib.request
from pathlib import Path


def get_log_dir() -> Path:
    if sys.platform == "win32":
        return Path(os.getenv("LOCALAPPDATA", Path.home())) / "QueueSense"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Logs" / "QueueSense"
    return Path.home() / ".local" / "state" / "QueueSense"


def configure_frozen_streams() -> None:
    """Ensure stdout/stderr exist in PyInstaller GUI builds (console=False) before imports."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    log_dir = get_log_dir()
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = open(log_dir / "desktop.log", "a", encoding="utf-8", buffering=1)
    if sys.stdout is None:
        sys.stdout = log_file
    if sys.stderr is None:
        sys.stderr = log_file


if __name__ == "__main__":
    multiprocessing.freeze_support()
    configure_frozen_streams()

import uvicorn  # noqa: E402

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from queuesense_hub.app import RESOURCE_ROOT, create_app  # noqa: E402
from queuesense_hub.desktop_installer import install_to_pc, uninstall_from_pc  # noqa: E402


def find_available_port(preferred: int = 8000) -> int:
    for port in (preferred, 8010, 8080, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return int(s.getsockname()[1])
            except OSError:
                continue
    return 8000


def wait_for_server(port: int, timeout_sec: float = 20.0) -> bool:
    deadline = time.monotonic() + timeout_sec
    url = f"http://127.0.0.1:{port}/health"
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1.0) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.15)
    return False


def main() -> int:
    configure_frozen_streams()
    parser = argparse.ArgumentParser(description="QueueSense Studio Desktop App")
    parser.add_argument(
        "--headless-smoke",
        action="store_true",
        help="Start server, verify /desktop & USB API, and exit cleanly (for CI/tests).",
    )
    parser.add_argument(
        "--install",
        action="store_true",
        help="Install QueueSense Studio into user Applications with Desktop & Start Menu shortcuts.",
    )
    parser.add_argument(
        "--uninstall",
        action="store_true",
        help="Remove QueueSense Studio shortcuts and Windows installation entry.",
    )
    args = parser.parse_args()

    if args.install:
        install_to_pc(RESOURCE_ROOT)
        return 0
    if args.uninstall:
        uninstall_from_pc(RESOURCE_ROOT)
        return 0

    port = find_available_port(int(os.getenv("QUEUESENSE_PORT", "8000")))
    app = create_app(enable_background_loop=True)
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_config=None)
    server = uvicorn.Server(config)

    srv_thread = threading.Thread(target=server.run, name="queuesense-server", daemon=True)
    srv_thread.start()

    if not wait_for_server(port):
        print("Failed to start local QueueSense Hub server.", file=sys.stderr)
        return 1

    if args.headless_smoke:
        for path in ("/health", "/desktop", "/api/v1/usb/status", "/api/v1/project/assets"):
            with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=2.0) as r:
                assert r.status == 200, f"Unexpected status {r.status} for {path}"
        server.should_exit = True
        srv_thread.join(timeout=3.0)
        return 0

    try:
        import webview

        webview.create_window(
            title="QueueSense Studio — USB Hardware & Store Command Center",
            url=f"http://127.0.0.1:{port}/desktop",
            width=1360,
            height=880,
            min_size=(1024, 680),
            background_color="#050914",
        )
        webview.start()
    except Exception as exc:
        print(f"WebView fallback triggered: {exc}", file=sys.stderr)
        import webbrowser

        webbrowser.open(f"http://127.0.0.1:{port}/desktop")
        try:
            while srv_thread.is_alive():
                time.sleep(0.5)
        except KeyboardInterrupt:
            pass
    finally:
        server.should_exit = True
        srv_thread.join(timeout=3.0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
