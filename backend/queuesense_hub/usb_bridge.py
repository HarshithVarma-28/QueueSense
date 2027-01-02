"""Plug-and-play USB Serial Bridge with hardware handshake verification for QueueSense ESP32 nodes."""

from __future__ import annotations

import json
import threading
import time
from collections import deque
from collections.abc import Callable
from contextlib import suppress
from datetime import datetime
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, Field

try:
    import serial
    import serial.tools.list_ports

    PYSERIAL_AVAILABLE = True
except ImportError:  # pragma: no cover
    serial = None
    PYSERIAL_AVAILABLE = False

from .models import LaneTelemetryIn

if TYPE_CHECKING:
    from .simulator import MultiLaneManager

ESP32_USB_KEYWORDS = (
    "cp210",
    "ch340",
    "ch341",
    "ch910",
    "ftdi",
    "espressif",
    "usb serial",
    "uart",
    "silicon labs",
)
ESP32_USB_VIDS = {0x10C4, 0x1A86, 0x303A, 0x0403}
HANDSHAKE_TIMEOUT_SEC = 3.5


class UsbPortInfo(BaseModel):
    """Detected Windows/macOS Serial/USB port metadata."""

    device: str
    description: str
    manufacturer: str = ""
    vid: int | None = None
    pid: int | None = None
    vid_pid: str = ""
    is_esp32_likely: bool = False


class UsbStatusSnapshot(BaseModel):
    """Live USB hardware connection state, verification status, digital twin, and serial log."""

    connected: bool = False
    verified: bool = False
    verification_state: str = "disconnected"  # disconnected | verifying | verified | unverified | virtual
    verification_detail: str = "No USB hardware connected"
    mode: str = "disconnected"  # disconnected | hardware | virtual
    port: str | None = None
    device_chip: str = ""
    vid_pid: str = ""
    baudrate: int = 115200
    auto_connect: bool = True
    firmware_version: str = "1.1.0"
    last_packet_at: str | None = None
    available_ports: list[UsbPortInfo] = Field(default_factory=list)
    device_telemetry: dict[str, Any] = Field(default_factory=dict)
    serial_logs: list[str] = Field(default_factory=list)
    last_error: str | None = None


class UsbSerialBridge:
    """Thread-safe USB COM port scanner, handshake verifier, and bidirectional bridge."""

    def __init__(
        self,
        manager: MultiLaneManager,
        on_update: Callable[[], None] | None = None,
    ) -> None:
        self._manager = manager
        self._on_update = on_update
        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

        self.auto_connect: bool = True
        self.connected: bool = False
        self.verified: bool = False
        self.verification_state: str = "disconnected"
        self.verification_detail: str = "No USB hardware connected"
        self.mode: str = "disconnected"
        self.port: str | None = None
        self.device_chip: str = ""
        self.vid_pid: str = ""
        self.baudrate: int = 115200
        self.firmware_version: str = "1.1.0"
        self.last_packet_at: str | None = None
        self.last_error: str | None = None
        self._serial_conn: Any = None
        self._connect_monotonic: float = 0.0
        self._logs: deque[str] = deque(maxlen=80)
        self._device_telemetry: dict[str, Any] = self._idle_telemetry()
        self._virtual_uptime_start = time.monotonic()

    @staticmethod
    def _idle_telemetry() -> dict[str, Any]:
        return {
            "lane_id": "LANE-01",
            "lane_label": "KLH B08",
            "queue_count": 0,
            "avg_billing_min": 2.0,
            "estimated_wait_min": 0.0,
            "status_band": "FAST",
            "desk_busy": False,
            "desk_distance_cm": 0.0,
            "total_served": 0,
            "uptime_sec": 0,
            "last_event": "Awaiting USB connection",
        }

    def _log(self, msg: str) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        with self._lock:
            self._logs.append(f"[{ts}] {msg}")

    @staticmethod
    def scan_ports() -> list[UsbPortInfo]:
        """Enumerate connected serial COM/tty ports and flag likely ESP32 boards."""
        if not PYSERIAL_AVAILABLE:
            return []
        ports: list[UsbPortInfo] = []
        for p in serial.tools.list_ports.comports():
            desc = (p.description or "").strip()
            mfg = (p.manufacturer or "").strip()
            combined = f"{desc} {mfg} {p.hwid or ''}".lower()
            likely = (p.vid in ESP32_USB_VIDS) or any(k in combined for k in ESP32_USB_KEYWORDS)
            vid_pid = f"{p.vid:04X}:{p.pid:04X}" if (p.vid is not None and p.pid is not None) else ""
            ports.append(
                UsbPortInfo(
                    device=p.device,
                    description=desc or p.device,
                    manufacturer=mfg,
                    vid=p.vid,
                    pid=p.pid,
                    vid_pid=vid_pid,
                    is_esp32_likely=likely,
                )
            )
        ports.sort(key=lambda item: (not item.is_esp32_likely, item.device))
        return ports

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, name="queuesense-usb", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        self.disconnect()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)

    def _sync_manager_usb_flags(self) -> None:
        self._manager.set_usb_link(
            connected=self.connected,
            verified=self.verified,
            port=self.port,
            mode=self.mode,
        )

    def connect(self, port: str, baudrate: int = 115200) -> UsbStatusSnapshot:
        """Connect to a physical COM/tty port (with handshake verification) or 'VIRTUAL'."""
        with self._lock:
            self.disconnect()
            self.last_error = None
            if port.upper() == "VIRTUAL":
                self.connected = True
                self.verified = True
                self.verification_state = "virtual"
                self.verification_detail = "Virtual USB ESP32 Digital Twin active (simulated link)"
                self.mode = "virtual"
                self.port = "USB-VIRTUAL"
                self.device_chip = "Virtual ESP32-WROOM-32"
                self.vid_pid = "SIM:0001"
                self.baudrate = baudrate
                self.last_packet_at = datetime.now().strftime("%H:%M:%S")
                self._virtual_uptime_start = time.monotonic()
                self._device_telemetry = self._idle_telemetry()
                self._device_telemetry["desk_distance_cm"] = 180.0
                self._device_telemetry["last_event"] = "Virtual USB ESP32 paired"
                self._sync_manager_usb_flags()
                self._sync_telemetry_into_hub(self._device_telemetry)
                self._log("Connected to Virtual USB ESP32 Digital Twin (115200 baud)")
                return self.get_status()

            if not PYSERIAL_AVAILABLE:
                self.last_error = "pyserial is not available in this environment."
                return self.get_status()

            port_meta = next((p for p in self.scan_ports() if p.device == port), None)
            try:
                conn = serial.Serial(port=port, baudrate=baudrate, timeout=0.25)
                self._serial_conn = conn
                self.connected = True
                self.verified = False
                self.verification_state = "verifying"
                self.verification_detail = f"Port {port} open — verifying QueueSense ESP32 handshake..."
                self.mode = "hardware"
                self.port = port
                self.device_chip = port_meta.description if port_meta else port
                self.vid_pid = port_meta.vid_pid if port_meta else ""
                self.baudrate = baudrate
                self._connect_monotonic = time.monotonic()
                self._sync_manager_usb_flags()
                self._log(f"Opened {port} ({self.device_chip}) @ {baudrate} baud — sending PING/STATUS...")
                conn.write(b"PING\nSTATUS\n")
            except (OSError, ValueError) as exc:
                self.connected = False
                self.verified = False
                self.verification_state = "disconnected"
                self.verification_detail = f"Could not open {port}"
                self.mode = "disconnected"
                self.port = None
                self.device_chip = ""
                self.vid_pid = ""
                self.last_error = f"Could not open {port}: {exc}"
                self._sync_manager_usb_flags()
                self._log(f"USB error on {port}: {exc}")
        return self.get_status()

    def verify_port(self) -> UsbStatusSnapshot:
        """Re-send QueueSense PING + STATUS handshake to verify connected physical port."""
        with self._lock:
            if not self.connected:
                self.last_error = "Connect a USB port first before verifying."
                return self.get_status()
            if self.mode == "virtual":
                self.verified = True
                self.verification_state = "virtual"
                return self.get_status()
            if self._serial_conn is not None:
                try:
                    self.verification_state = "verifying"
                    self.verification_detail = f"Re-verifying QueueSense handshake on {self.port}..."
                    self._connect_monotonic = time.monotonic()
                    self._serial_conn.write(b"PING\nSTATUS\n")
                    self._log(f"TX -> PING / STATUS (verifying {self.port})")
                except OSError as exc:
                    self.last_error = f"Verification write failed: {exc}"
                    self.disconnect()
        return self.get_status()

    def disconnect(self) -> UsbStatusSnapshot:
        with self._lock:
            if self._serial_conn is not None:
                with suppress(OSError):
                    self._serial_conn.close()
                self._serial_conn = None
            was_port = self.port
            self.connected = False
            self.verified = False
            self.verification_state = "disconnected"
            self.verification_detail = "No USB hardware connected"
            self.mode = "disconnected"
            self.port = None
            self.device_chip = ""
            self.vid_pid = ""
            self.last_packet_at = None
            self._device_telemetry = self._idle_telemetry()
            self._manager.remove_usb_lanes()
            self._sync_manager_usb_flags()
            if was_port:
                self._log(f"Disconnected from {was_port} — Hub & Kiosk returned to standby")
        return self.get_status()

    def send_command(self, command: str) -> UsbStatusSnapshot:
        """Send command ('ENTRY', 'EXIT', 'RESET', 'PING', 'STATUS', 'SET_AVG:1.8') to USB device."""
        clean = command.strip()
        if not clean:
            return self.get_status()
        with self._lock:
            if not self.connected:
                self.last_error = "No USB ESP32 connected. Plug in USB or enable Virtual Demo."
                return self.get_status()

            if self.mode == "virtual":
                self._handle_virtual_command(clean)
                return self.get_status()

            if self._serial_conn is not None:
                try:
                    self._serial_conn.write((clean + "\n").encode("utf-8"))
                    self._log(f"TX -> {clean}")
                except OSError as exc:
                    self.last_error = f"USB write failed: {exc}"
                    self.disconnect()
        return self.get_status()

    def _handle_virtual_command(self, cmd: str) -> None:
        upper = cmd.upper()
        t = self._device_telemetry
        if upper in ("ENTRY", "+1"):
            t["queue_count"] = int(t.get("queue_count", 0)) + 1
            t["last_event"] = "+1 Entry (USB App)"
        elif upper in ("EXIT", "-1"):
            if int(t.get("queue_count", 0)) > 0:
                t["queue_count"] = int(t["queue_count"]) - 1
            t["total_served"] = int(t.get("total_served", 0)) + 1
            t["last_event"] = "-1 Exit (USB App)"
        elif upper == "RESET":
            t["queue_count"] = 0
            t["avg_billing_min"] = 2.0
            t["total_served"] = 0
            t["desk_busy"] = False
            t["desk_distance_cm"] = 180.0
            t["last_event"] = "Reset (USB App)"
        elif upper == "DESK_TOGGLE":
            busy = not bool(t.get("desk_busy", False))
            t["desk_busy"] = busy
            t["desk_distance_cm"] = 42.0 if busy else 185.0
            t["last_event"] = "Ultrasonic Desk BUSY (42 cm)" if busy else "Ultrasonic Desk FREE"
        elif upper.startswith("SET_AVG:"):
            try:
                val = max(0.3, min(15.0, float(upper.split(":", 1)[1])))
                t["avg_billing_min"] = round(val, 2)
                t["last_event"] = f"Calibrated Avg: {val:.2f}m"
            except ValueError:
                pass
        elif upper == "PING":
            self._log('RX <- QS_PONG:{"device":"Virtual-ESP32","firmware":"1.1.0"}')
            return

        t["uptime_sec"] = int(time.monotonic() - self._virtual_uptime_start)
        wait = round(int(t["queue_count"]) * float(t["avg_billing_min"]), 2)
        t["estimated_wait_min"] = wait
        t["status_band"] = "FAST" if wait <= 5.0 else ("MODERATE" if wait <= 10.0 else "BUSY")
        self.last_packet_at = datetime.now().strftime("%H:%M:%S")
        self._sync_telemetry_into_hub(t)
        self._log(f"TX -> {cmd} | count={t['queue_count']} wait={wait:.1f}m")
        if self._on_update:
            self._on_update()

    def _sync_telemetry_into_hub(self, data: dict[str, Any]) -> None:
        with suppress(ValueError, TypeError):
            pkt = LaneTelemetryIn(
                lane_id=str(data.get("lane_id", "LANE-01")),
                lane_label=str(data.get("lane_label", f"USB Counter ({self.port or 'ESP32'})")),
                queue_count=max(0, int(data.get("queue_count", 0))),
                avg_billing_min=max(0.3, float(data.get("avg_billing_min", 2.0))),
                estimated_wait_min=float(data.get("estimated_wait_min", 0.0)),
                desk_busy=bool(data.get("desk_busy", False)),
                desk_distance_cm=float(data.get("desk_distance_cm", 180.0)),
                total_served=max(0, int(data.get("total_served", 0))),
                uptime_sec=max(0, int(data.get("uptime_sec", 0))),
                last_event=str(data.get("last_event", "USB Live Sync")),
            )
            self._manager.ingest_hardware_telemetry(pkt)

    def _mark_verified(self, detail_note: str) -> None:
        was_verified = self.verified
        self.verified = True
        self.verification_state = "verified"
        self.verification_detail = f"Verified QueueSense ESP32 on {self.port} ({detail_note})"
        self.last_packet_at = datetime.now().strftime("%H:%M:%S")
        self._sync_manager_usb_flags()
        if not was_verified:
            self._log(f"VERIFIED ✓ {self.verification_detail}")

    def _process_serial_line(self, raw: str) -> None:
        line = raw.strip()
        if not line:
            return
        if line.startswith("QS_JSON:"):
            payload = line[len("QS_JSON:") :]
            try:
                data = json.loads(payload)
                with self._lock:
                    self._device_telemetry = data
                    self._mark_verified(f"v{self.firmware_version} • {self.baudrate} baud")
                    self._sync_telemetry_into_hub(data)
                if self._on_update:
                    self._on_update()
                return
            except json.JSONDecodeError:
                pass
        if line.startswith("QS_PONG:"):
            try:
                info = json.loads(line[len("QS_PONG:") :])
                with self._lock:
                    self.firmware_version = str(info.get("firmware", self.firmware_version))
                    self._mark_verified(f"v{self.firmware_version} • {info.get('device', 'ESP32')}")
            except json.JSONDecodeError:
                pass
            self._log(f"RX <- {line}")
            return
        # Recognize legacy QueueSense serial banner if older firmware is flashed
        if any(tag in line for tag in ("QueueSense", "[QUEUE]", "[DISPLAY]", "[WIFI]")):
            with self._lock:
                self._mark_verified("QueueSense serial stream")
        self._log(f"RX <- {line}")

    def _run_loop(self) -> None:
        last_scan = 0.0
        while not self._stop_event.is_set():
            now = time.monotonic()
            # 1. Auto-detect newly plugged ESP32 USB ports every 2.0s
            if not self.connected and self.auto_connect and (now - last_scan >= 2.0):
                last_scan = now
                ports = self.scan_ports()
                esp_ports = [p for p in ports if p.is_esp32_likely]
                if esp_ports:
                    self.connect(esp_ports[0].device, self.baudrate)

            # 2. Read incoming lines & check verification timeout on physical port
            if self.connected and self.mode == "hardware" and self._serial_conn is not None:
                try:
                    raw = self._serial_conn.readline()
                    if raw:
                        text = raw.decode("utf-8", errors="replace")
                        self._process_serial_line(text)
                    elif (
                        not self.verified
                        and self.verification_state == "verifying"
                        and (now - self._connect_monotonic >= HANDSHAKE_TIMEOUT_SEC)
                    ):
                        with self._lock:
                            self.verification_state = "unverified"
                            self.verification_detail = (
                                f"Port {self.port} is connected, but no QueueSense handshake "
                                "was received yet. Confirm baud 115200 or click Verify Port."
                            )
                            self._sync_manager_usb_flags()
                            self._log(f"WARN: {self.port} unverified after {HANDSHAKE_TIMEOUT_SEC:.1f}s")
                except OSError as exc:
                    self._log(f"USB link lost: {exc}")
                    self.disconnect()
            else:
                if self.connected and self.mode == "virtual":
                    with self._lock:
                        self._device_telemetry["uptime_sec"] = int(
                            now - self._virtual_uptime_start
                        )
                time.sleep(0.25)

    def get_status(self) -> UsbStatusSnapshot:
        with self._lock:
            return UsbStatusSnapshot(
                connected=self.connected,
                verified=self.verified,
                verification_state=self.verification_state,
                verification_detail=self.verification_detail,
                mode=self.mode,
                port=self.port,
                device_chip=self.device_chip,
                vid_pid=self.vid_pid,
                baudrate=self.baudrate,
                auto_connect=self.auto_connect,
                firmware_version=self.firmware_version,
                last_packet_at=self.last_packet_at,
                available_ports=self.scan_ports(),
                device_telemetry=dict(self._device_telemetry),
                serial_logs=list(self._logs),
                last_error=self.last_error,
            )
