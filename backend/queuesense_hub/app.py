"""FastAPI application for QueueSense Multi-Lane Command Center, Desktop USB Hub & Customer Signage."""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys
from contextlib import asynccontextmanager, suppress
from pathlib import Path

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .desktop_installer import get_install_status, install_to_pc, uninstall_from_pc
from .engine import calculate_business_roi
from .models import DeskUpdateIn, LaneTelemetryIn, RoiAnalysis, RoiRequest, StoreSnapshot
from .simulator import MultiLaneManager
from .storage import TelemetryStore
from .usb_bridge import UsbSerialBridge, UsbStatusSnapshot


def resolve_resource_root() -> Path:
    """Resolve asset root in PyInstaller bundles, git checkouts, or pip wheel installs."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass)
    repo_candidate = Path(__file__).resolve().parents[2]
    if (repo_candidate / "dashboard").exists():
        return repo_candidate
    share_candidate = Path(sys.prefix) / "share" / "queuesense"
    if (share_candidate / "dashboard").exists():
        return share_candidate
    return repo_candidate


RESOURCE_ROOT = resolve_resource_root()
DASHBOARD_DIR = RESOURCE_ROOT / "dashboard"
MEDIA_DIR = RESOURCE_ROOT / "media"
HARDWARE_DIR = RESOURCE_ROOT / "hardware"
FIRMWARE_DIR = RESOURCE_ROOT / "firmware"
DOCS_DIR = RESOURCE_ROOT / "docs"


def default_db_path() -> str:
    env_db = os.getenv("QUEUESENSE_DB_PATH")
    if env_db:
        return env_db
    if getattr(sys, "frozen", False):
        if sys.platform == "win32":
            app_data = Path(os.getenv("LOCALAPPDATA", Path.home())) / "QueueSense"
        elif sys.platform == "darwin":
            app_data = Path.home() / "Library" / "Application Support" / "QueueSense"
        else:
            app_data = Path.home() / ".local" / "share" / "QueueSense"
        app_data.mkdir(parents=True, exist_ok=True)
        return str(app_data / "queuesense_telemetry.db")
    return str(RESOURCE_ROOT / "queuesense_telemetry.db")


class UsbConnectRequest(BaseModel):
    port: str
    baudrate: int = 115200


class UsbCommandRequest(BaseModel):
    command: str


class UsbAutoConnectRequest(BaseModel):
    enabled: bool


class OpenAssetRequest(BaseModel):
    relative_path: str


class ConnectionHub:
    """Manages active WebSocket clients subscribed to real-time lane broadcasts."""

    def __init__(self) -> None:
        self.clients: set[WebSocket] = set()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self.clients.add(ws)

    def disconnect(self, ws: WebSocket) -> None:
        self.clients.discard(ws)

    async def broadcast_json(self, payload: str) -> None:
        stale: list[WebSocket] = []
        for ws in list(self.clients):
            try:
                await ws.send_text(payload)
            except Exception:
                stale.append(ws)
        for ws in stale:
            self.clients.discard(ws)


def create_app(db_path: str | Path | None = None, enable_background_loop: bool = True) -> FastAPI:
    """Create and configure a QueueSense Hub FastAPI instance."""
    manager = MultiLaneManager(rng_seed=42)
    store = TelemetryStore(db_path or default_db_path())
    ws_hub = ConnectionHub()
    usb_bridge = UsbSerialBridge(manager=manager)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        task: asyncio.Task | None = None
        if enable_background_loop:
            usb_bridge.start()

            async def tick_loop() -> None:
                tick_count = 0
                while True:
                    await asyncio.sleep(1.0)
                    manager.step_simulation(1.0)
                    snap = manager.build_snapshot()
                    await ws_hub.broadcast_json(snap.model_dump_json())
                    tick_count += 1
                    if tick_count % 5 == 0:
                        store.record_snapshot(snap.lanes)

            task = asyncio.create_task(tick_loop())
        try:
            yield
        finally:
            if enable_background_loop:
                usb_bridge.stop()
            if task is not None:
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task

    app = FastAPI(
        title="QueueSense Hub API",
        version="1.1.0",
        description="Edge-to-cloud multi-lane queue telemetry, USB desktop bridge, and retail ROI API.",
        lifespan=lifespan,
    )
    app.state.manager = manager
    app.state.store = store
    app.state.ws_hub = ws_hub
    app.state.usb_bridge = usb_bridge

    if DASHBOARD_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(DASHBOARD_DIR)), name="static")
    if MEDIA_DIR.exists():
        app.mount("/assets/media", StaticFiles(directory=str(MEDIA_DIR)), name="media_assets")
    if HARDWARE_DIR.exists():
        app.mount("/assets/hardware", StaticFiles(directory=str(HARDWARE_DIR)), name="hw_assets")
    if DOCS_DIR.exists():
        app.mount("/assets/docs", StaticFiles(directory=str(DOCS_DIR)), name="doc_assets")

    @app.get("/", include_in_schema=False)
    async def serve_dashboard():
        index_file = DASHBOARD_DIR / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
        return JSONResponse({"service": "QueueSense Hub", "docs": "/docs"})

    @app.get("/desktop", include_in_schema=False)
    async def serve_desktop():
        desktop_file = DASHBOARD_DIR / "desktop.html"
        if desktop_file.exists():
            return FileResponse(desktop_file)
        return FileResponse(DASHBOARD_DIR / "index.html")

    @app.get("/kiosk", include_in_schema=False)
    async def serve_kiosk():
        kiosk_file = DASHBOARD_DIR / "kiosk.html"
        if kiosk_file.exists():
            return FileResponse(kiosk_file)
        return FileResponse(DASHBOARD_DIR / "index.html")

    @app.get("/health")
    async def health() -> dict[str, object]:
        return {
            "status": "ok",
            "service": "queuesense-hub",
            "lanes_active": len(manager.lanes),
            "simulator_running": manager.simulator_running,
            "usb_connected": usb_bridge.connected,
            "usb_port": usb_bridge.port,
        }

    # --- Multi-Lane Store Hub ---
    @app.get("/api/v1/lanes", response_model=StoreSnapshot)
    async def get_lanes() -> StoreSnapshot:
        return manager.build_snapshot()

    @app.post("/api/v1/telemetry", response_model=StoreSnapshot)
    async def ingest_telemetry(pkt: LaneTelemetryIn) -> StoreSnapshot:
        manager.ingest_hardware_telemetry(pkt)
        snap = manager.build_snapshot()
        store.record_snapshot(snap.lanes)
        await ws_hub.broadcast_json(snap.model_dump_json())
        return snap

    @app.post("/api/v1/lanes/{lane_id}/entry", response_model=StoreSnapshot)
    async def lane_entry(lane_id: str) -> StoreSnapshot:
        manager.record_entry(lane_id, source="Hub UI")
        snap = manager.build_snapshot()
        await ws_hub.broadcast_json(snap.model_dump_json())
        return snap

    @app.post("/api/v1/lanes/{lane_id}/exit", response_model=StoreSnapshot)
    async def lane_exit(lane_id: str) -> StoreSnapshot:
        manager.record_exit(lane_id, source="Hub UI")
        snap = manager.build_snapshot()
        await ws_hub.broadcast_json(snap.model_dump_json())
        return snap

    @app.post("/api/v1/lanes/{lane_id}/desk", response_model=StoreSnapshot)
    async def lane_desk(lane_id: str, body: DeskUpdateIn) -> StoreSnapshot:
        if lane_id not in manager.lanes:
            raise HTTPException(status_code=404, detail=f"Unknown lane {lane_id}")
        manager.update_desk(lane_id, body)
        snap = manager.build_snapshot()
        await ws_hub.broadcast_json(snap.model_dump_json())
        return snap

    @app.post("/api/v1/lanes/{lane_id}/reset", response_model=StoreSnapshot)
    async def lane_reset(lane_id: str) -> StoreSnapshot:
        manager.reset_lane(lane_id)
        snap = manager.build_snapshot()
        await ws_hub.broadcast_json(snap.model_dump_json())
        return snap

    @app.post("/api/v1/simulator/toggle")
    async def toggle_simulator() -> dict[str, bool]:
        manager.set_simulator_enabled(not manager.simulator_running)
        snap = manager.build_snapshot()
        await ws_hub.broadcast_json(snap.model_dump_json())
        return {"simulator_running": manager.simulator_running}

    @app.post("/api/v1/analytics/roi", response_model=RoiAnalysis)
    async def compute_roi(req: RoiRequest) -> RoiAnalysis:
        return calculate_business_roi(req)

    @app.get("/api/v1/analytics/history")
    async def get_history(limit: int = 80) -> dict[str, object]:
        return {"items": store.fetch_recent_history(min(max(limit, 1), 500))}

    # --- USB ESP32 Plug-and-Play Bridge ---
    @app.get("/api/v1/usb/status", response_model=UsbStatusSnapshot)
    async def usb_status() -> UsbStatusSnapshot:
        return usb_bridge.get_status()

    @app.post("/api/v1/usb/connect", response_model=UsbStatusSnapshot)
    async def usb_connect(req: UsbConnectRequest) -> UsbStatusSnapshot:
        status = usb_bridge.connect(req.port, req.baudrate)
        await ws_hub.broadcast_json(manager.build_snapshot().model_dump_json())
        return status

    @app.post("/api/v1/usb/disconnect", response_model=UsbStatusSnapshot)
    async def usb_disconnect() -> UsbStatusSnapshot:
        status = usb_bridge.disconnect()
        await ws_hub.broadcast_json(manager.build_snapshot().model_dump_json())
        return status

    @app.post("/api/v1/usb/verify", response_model=UsbStatusSnapshot)
    async def usb_verify() -> UsbStatusSnapshot:
        status = usb_bridge.verify_port()
        await ws_hub.broadcast_json(manager.build_snapshot().model_dump_json())
        return status

    @app.post("/api/v1/usb/command", response_model=UsbStatusSnapshot)
    async def usb_command(req: UsbCommandRequest) -> UsbStatusSnapshot:
        status = usb_bridge.send_command(req.command)
        await ws_hub.broadcast_json(manager.build_snapshot().model_dump_json())
        return status

    @app.post("/api/v1/usb/autoconnect", response_model=UsbStatusSnapshot)
    async def usb_autoconnect(req: UsbAutoConnectRequest) -> UsbStatusSnapshot:
        usb_bridge.auto_connect = req.enabled
        return usb_bridge.get_status()

    # --- Project Assets, Firmware & PC Installation ---
    @app.get("/api/v1/app/install-status")
    async def app_install_status() -> dict[str, object]:
        return get_install_status(RESOURCE_ROOT)

    @app.post("/api/v1/app/install")
    async def app_install() -> dict[str, object]:
        try:
            return install_to_pc(RESOURCE_ROOT)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/v1/app/uninstall")
    async def app_uninstall() -> dict[str, object]:
        return uninstall_from_pc(RESOURCE_ROOT)

    @app.get("/api/v1/project/firmware/download")
    async def download_firmware():
        ino_path = FIRMWARE_DIR / "QueueSense" / "QueueSense.ino"
        if not ino_path.exists():
            raise HTTPException(status_code=404, detail="Firmware file not found")
        return FileResponse(ino_path, filename="QueueSense.ino", media_type="text/plain")

    @app.get("/api/v1/project/docs")
    async def get_project_docs() -> dict[str, str]:
        doc_files = {
            "wiring": HARDWARE_DIR / "WIRING_AND_BOM.md",
            "assembly": DOCS_DIR / "ASSEMBLY_GUIDE.md",
            "architecture": DOCS_DIR / "ARCHITECTURE.md",
            "business": DOCS_DIR / "BUSINESS_CASE_AND_ROI.md",
            "api": DOCS_DIR / "API_SPEC.md",
        }
        return {
            key: path.read_text(encoding="utf-8") if path.exists() else ""
            for key, path in doc_files.items()
        }

    @app.get("/api/v1/project/assets")
    async def list_project_assets() -> dict[str, object]:
        ino_path = FIRMWARE_DIR / "QueueSense" / "QueueSense.ino"
        ino_code = ino_path.read_text(encoding="utf-8") if ino_path.exists() else ""
        videos = sorted([p.name for p in (MEDIA_DIR / "videos").glob("*.mp4")]) if (MEDIA_DIR / "videos").exists() else []
        photos = sorted([p.name for p in (MEDIA_DIR / "photos").glob("*.*")]) if (MEDIA_DIR / "photos").exists() else []
        decks = sorted([p.name for p in (DOCS_DIR / "presentations").glob("*.*")]) if (DOCS_DIR / "presentations").exists() else []
        return {
            "videos": videos,
            "photos": photos,
            "presentations": decks,
            "firmware_lines": len(ino_code.splitlines()),
            "firmware_code": ino_code,
            "firmware_snippet": "\n".join(ino_code.splitlines()[:120]),
            "resource_root": str(RESOURCE_ROOT),
        }

    @app.post("/api/v1/project/open")
    async def open_project_asset(req: OpenAssetRequest) -> dict[str, str]:
        target = (RESOURCE_ROOT / req.relative_path).resolve()
        if not str(target).startswith(str(RESOURCE_ROOT.resolve())) or not target.exists():
            raise HTTPException(status_code=404, detail="Requested project asset not found")
        if sys.platform == "win32":
            os.startfile(str(target))  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(target)])
        else:
            subprocess.Popen(["xdg-open", str(target)])
        return {"opened": str(target)}

    @app.websocket("/ws/live")
    async def websocket_live(ws: WebSocket) -> None:
        await ws_hub.connect(ws)
        try:
            await ws.send_text(manager.build_snapshot().model_dump_json())
            while True:
                await ws.receive_text()
        except WebSocketDisconnect:
            ws_hub.disconnect(ws)
        except Exception:
            ws_hub.disconnect(ws)

    return app


app = create_app()
