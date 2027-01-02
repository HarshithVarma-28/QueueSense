"""Integration tests for QueueSense FastAPI REST & WebSocket Hub."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from queuesense_hub.app import create_app


class TestQueueSenseHubAPI(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        db_file = Path(self._tmp.name) / "test_telemetry.db"
        self.app = create_app(db_path=db_file, enable_background_loop=False)
        self.client = TestClient(self.app)

    def tearDown(self) -> None:
        self.client.close()
        self._tmp.cleanup()

    def test_health_and_ui_routes(self) -> None:
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "ok")

        dash = self.client.get("/")
        self.assertEqual(dash.status_code, 200)
        self.assertIn("QueueSense Multi-Lane Command Center", dash.text)

        kiosk = self.client.get("/kiosk")
        self.assertEqual(kiosk.status_code, 200)
        self.assertIn("Know Your Wait Before You Stand", kiosk.text)

        # Default realistic state: standby with zero simulated lanes until USB connects
        snap = self.client.get("/api/v1/lanes").json()
        self.assertEqual(snap["active_mode"], "standby")
        self.assertEqual(snap["lanes"], [])
        self.assertFalse(snap["usb_connected"])

    def test_hardware_telemetry_ingest_and_persistence(self) -> None:
        payload = {
            "lane_id": "LANE-99",
            "lane_label": "KLH Canteen Counter",
            "queue_count": 4,
            "avg_billing_min": 2.0,
            "desk_busy": True,
            "desk_distance_cm": 38.5,
            "total_served": 13,
            "uptime_sec": 420,
            "last_event": "+1 Entry (IR Gate)",
        }
        resp = self.client.post("/api/v1/telemetry", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        lane99 = next(lane for lane in data["lanes"] if lane["lane_id"] == "LANE-99")
        self.assertEqual(lane99["estimated_wait_min"], 8.0)
        self.assertEqual(lane99["status_band"], "MODERATE")
        self.assertEqual(lane99["source"], "esp32-hardware")

        hist = self.client.get("/api/v1/analytics/history?limit=20")
        self.assertEqual(hist.status_code, 200)
        self.assertTrue(any(item["lane_id"] == "LANE-99" for item in hist.json()["items"]))

    def test_lane_actions_and_simulator_toggle(self) -> None:
        self.client.post("/api/v1/lanes/LANE-01/reset")
        r_in = self.client.post("/api/v1/lanes/LANE-01/entry")
        self.assertEqual(r_in.status_code, 200)
        lane1 = next(lane for lane in r_in.json()["lanes"] if lane["lane_id"] == "LANE-01")
        self.assertEqual(lane1["queue_count"], 1)

        r_desk = self.client.post(
            "/api/v1/lanes/LANE-01/desk",
            json={"busy": False, "distance_cm": 160.0, "service_seconds": 60.0},
        )
        self.assertEqual(r_desk.status_code, 200)
        lane1_after = next(lane for lane in r_desk.json()["lanes"] if lane["lane_id"] == "LANE-01")
        self.assertEqual(lane1_after["avg_billing_min"], 1.7)

        r_toggle = self.client.post("/api/v1/simulator/toggle")
        self.assertEqual(r_toggle.status_code, 200)
        self.assertTrue(r_toggle.json()["simulator_running"])
        r_toggle_off = self.client.post("/api/v1/simulator/toggle")
        self.assertFalse(r_toggle_off.json()["simulator_running"])

    def test_roi_endpoint_and_websocket_stream(self) -> None:
        roi = self.client.post(
            "/api/v1/analytics/roi",
            json={"num_lanes": 6, "daily_customers": 900, "avg_basket_value_inr": 500},
        )
        self.assertEqual(roi.status_code, 200)
        self.assertEqual(roi.json()["total_hardware_capex_inr"], 8670.0)

        with self.client.websocket_connect("/ws/live") as ws:
            msg = ws.receive_json()
            self.assertIn("lanes", msg)
            self.assertIn("fastest_lane_id", msg)


if __name__ == "__main__":
    unittest.main()
