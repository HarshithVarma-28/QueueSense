"""Tests for QueueSense USB Serial Bridge, Virtual USB Twin, and Desktop Studio endpoints."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from queuesense_hub.app import create_app


class TestQueueSenseUsbAndDesktop(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        db_file = Path(self._tmp.name) / "usb_test.db"
        self.app = create_app(db_path=db_file, enable_background_loop=False)
        self.client = TestClient(self.app)

    def tearDown(self) -> None:
        self.client.close()
        self._tmp.cleanup()

    def test_desktop_ui_and_assets_routes(self) -> None:
        resp = self.client.get("/desktop")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("QueueSense Studio", resp.text)
        self.assertIn("USB Plug &amp; Play Hardware Bridge", resp.text)

        assets = self.client.get("/api/v1/project/assets")
        self.assertEqual(assets.status_code, 200)
        data = assets.json()
        self.assertGreater(data["firmware_lines"], 400)
        self.assertIn("QueueSense_Real_Kit_Assembly_Guide.mp4", data["videos"])
        self.assertIn("breadboard_assembly.jpg", data["photos"])

        fw_dl = self.client.get("/api/v1/project/firmware/download")
        self.assertEqual(fw_dl.status_code, 200)
        self.assertIn("QS_JSON:", fw_dl.text)

        docs = self.client.get("/api/v1/project/docs")
        self.assertEqual(docs.status_code, 200)
        self.assertIn("HC-SR04", docs.json()["wiring"])

        inst = self.client.get("/api/v1/app/install-status")
        self.assertEqual(inst.status_code, 200)
        self.assertIn("is_installed", inst.json())

    def test_virtual_usb_connect_commands_and_hub_sync(self) -> None:
        st = self.client.get("/api/v1/usb/status")
        self.assertEqual(st.status_code, 200)
        self.assertFalse(st.json()["connected"])
        self.assertEqual(st.json()["verification_state"], "disconnected")

        # Hub must be in standby with no fake lanes when USB is disconnected
        hub_idle = self.client.get("/api/v1/lanes").json()
        self.assertEqual(hub_idle["active_mode"], "standby")
        self.assertEqual(hub_idle["lanes"], [])

        conn = self.client.post("/api/v1/usb/connect", json={"port": "VIRTUAL"})
        self.assertEqual(conn.status_code, 200)
        self.assertTrue(conn.json()["connected"])
        self.assertTrue(conn.json()["verified"])
        self.assertEqual(conn.json()["mode"], "virtual")

        # Send +1 Entry and calibrate avg speed over USB bridge
        self.client.post("/api/v1/usb/command", json={"command": "ENTRY"})
        res = self.client.post("/api/v1/usb/command", json={"command": "SET_AVG:1.5"})
        self.assertEqual(res.status_code, 200)
        tel = res.json()["device_telemetry"]
        self.assertEqual(tel["queue_count"], 1)
        self.assertEqual(tel["avg_billing_min"], 1.5)
        self.assertEqual(tel["estimated_wait_min"], 1.5)

        # Verify USB telemetry synced into Multi-Lane Hub
        hub_live = self.client.get("/api/v1/lanes").json()
        self.assertEqual(hub_live["active_mode"], "virtual_demo")
        lanes = hub_live["lanes"]
        lane1 = next(lane for lane in lanes if lane["lane_id"] == "LANE-01")
        self.assertEqual(lane1["source"], "esp32-hardware")
        self.assertEqual(lane1["queue_count"], 1)

        # Toggle desk & exit
        self.client.post("/api/v1/usb/command", json={"command": "DESK_TOGGLE"})
        res_exit = self.client.post("/api/v1/usb/command", json={"command": "EXIT"})
        self.assertEqual(res_exit.json()["device_telemetry"]["queue_count"], 0)
        self.assertEqual(res_exit.json()["device_telemetry"]["total_served"], 1)

        # Disconnecting USB returns Hub back to standby
        disc = self.client.post("/api/v1/usb/disconnect")
        self.assertFalse(disc.json()["connected"])
        hub_after = self.client.get("/api/v1/lanes").json()
        self.assertEqual(hub_after["active_mode"], "standby")
        self.assertEqual(hub_after["lanes"], [])

    def test_physical_port_handshake_verification(self) -> None:
        bridge = self.app.state.usb_bridge
        bridge.connected = True
        bridge.mode = "hardware"
        bridge.port = "COM4"
        bridge.verified = False
        bridge.verification_state = "verifying"

        bridge._process_serial_line('QS_PONG:{"device":"QueueSense-ESP32","firmware":"1.1.0"}')
        status = bridge.get_status()
        self.assertTrue(status.verified)
        self.assertEqual(status.verification_state, "verified")
        self.assertIn("COM4", status.verification_detail)

        bridge._process_serial_line(
            'QS_JSON:{"lane_id":"LANE-01","lane_label":"KLH B08","queue_count":2,'
            '"avg_billing_min":1.5,"estimated_wait_min":3.0,"status_band":"FAST",'
            '"desk_busy":true,"desk_distance_cm":44.0,"total_served":5,"uptime_sec":30,'
            '"last_event":"+1 Entry (IR Gate)"}'
        )
        hub = self.client.get("/api/v1/lanes").json()
        self.assertEqual(hub["active_mode"], "usb_live")
        self.assertEqual(hub["lanes"][0]["queue_count"], 2)
        bridge.disconnect()


if __name__ == "__main__":
    unittest.main()
