"""Unit tests for QueueSense math engine, anti-glitch FSM, load balancer, and ROI calculator."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from queuesense_hub.engine import (
    LaneSensorFSM,
    calculate_business_roi,
    classify_wait_band,
    compute_wait_minutes,
    generate_operational_alerts,
    recommend_fastest_lane,
    update_ewma_billing_speed,
)
from queuesense_hub.models import LaneState, RoiRequest, StatusBand


class TestQueueMathEngine(unittest.TestCase):
    def test_status_band_boundaries(self) -> None:
        self.assertEqual(classify_wait_band(0.0), StatusBand.FAST)
        self.assertEqual(classify_wait_band(5.0), StatusBand.FAST)
        self.assertEqual(classify_wait_band(5.1), StatusBand.MODERATE)
        self.assertEqual(classify_wait_band(10.0), StatusBand.MODERATE)
        self.assertEqual(classify_wait_band(10.1), StatusBand.BUSY)

    def test_compute_wait_minutes_clamps_inputs(self) -> None:
        self.assertEqual(compute_wait_minutes(4, 2.0), 8.0)
        self.assertEqual(compute_wait_minutes(-3, 2.0), 0.0)
        self.assertEqual(compute_wait_minutes(2, 0.05), 0.6)

    def test_ewma_rejects_glitches_and_updates_valid_service(self) -> None:
        # < 5s hand wave should be ignored
        self.assertEqual(update_ewma_billing_speed(2.0, 3.2), 2.0)
        # > 900s outlier should be ignored
        self.assertEqual(update_ewma_billing_speed(2.0, 1200.0), 2.0)
        # 60s = 1.0 min -> 0.7 * 2.0 + 0.3 * 1.0 = 1.70
        self.assertEqual(update_ewma_billing_speed(2.0, 60.0), 1.7)

    def test_ir_debounce_and_non_negative_invariant(self) -> None:
        fsm = LaneSensorFSM()
        # First entry beam break at t=0
        self.assertEqual(fsm.step_ir_gates(0, True, False), ["entry"])
        self.assertEqual(fsm.queue_count, 1)
        # Release and immediate bounce within 1500ms must be ignored
        fsm.step_ir_gates(200, False, False)
        self.assertEqual(fsm.step_ir_gates(800, True, False), [])
        self.assertEqual(fsm.queue_count, 1)
        # Entry after cooldown succeeds
        fsm.step_ir_gates(1000, False, False)
        self.assertEqual(fsm.step_ir_gates(1600, True, False), ["entry"])
        self.assertEqual(fsm.queue_count, 2)

        # Exit twice, then extra exit never goes negative
        self.assertEqual(fsm.step_ir_gates(2000, False, True), ["exit"])
        fsm.step_ir_gates(2200, False, False)
        self.assertEqual(fsm.step_ir_gates(3600, False, True), ["exit"])
        fsm.step_ir_gates(3800, False, False)
        self.assertEqual(fsm.step_ir_gates(5200, False, True), ["exit"])
        self.assertEqual(fsm.queue_count, 0)
        self.assertEqual(fsm.total_served, 3)

    def test_ultrasonic_three_sample_hysteresis_updates_speed(self) -> None:
        fsm = LaneSensorFSM(avg_billing_min=2.0)
        # 2 close readings should NOT trigger BUSY yet
        self.assertFalse(fsm.step_ultrasonic(1000, 45.0))
        self.assertFalse(fsm.step_ultrasonic(1250, 46.0))
        self.assertFalse(fsm.desk_busy)
        # 3rd steady reading starts billing stopwatch
        self.assertTrue(fsm.step_ultrasonic(1500, 44.0))
        self.assertTrue(fsm.desk_busy)

        # Customer stays for 60s, then 3 steady far readings stop timer
        self.assertFalse(fsm.step_ultrasonic(61000, 150.0))
        self.assertFalse(fsm.step_ultrasonic(61250, 155.0))
        self.assertTrue(fsm.step_ultrasonic(61500, 160.0))
        self.assertFalse(fsm.desk_busy)
        self.assertAlmostEqual(fsm.avg_billing_min, 1.7, places=2)

    def test_fastest_lane_and_operational_alerts(self) -> None:
        lanes = [
            LaneState(
                lane_id="LANE-01",
                lane_label="Express",
                queue_count=1,
                avg_billing_min=1.5,
                estimated_wait_min=1.5,
                status_band=StatusBand.FAST,
            ),
            LaneState(
                lane_id="LANE-02",
                lane_label="Main Trolley",
                queue_count=6,
                avg_billing_min=2.2,
                estimated_wait_min=13.2,
                status_band=StatusBand.BUSY,
            ),
        ]
        fastest = recommend_fastest_lane(lanes)
        self.assertIsNotNone(fastest)
        self.assertEqual(fastest.lane_id, "LANE-01")
        alerts = generate_operational_alerts(lanes)
        self.assertEqual(len(alerts), 2)
        self.assertEqual(alerts[0].severity, "high")

    def test_business_roi_payback_math(self) -> None:
        roi = calculate_business_roi(
            RoiRequest(
                num_lanes=4,
                daily_customers=600,
                avg_basket_value_inr=450.0,
                peak_walkout_rate_pct=8.0,
                walkout_recovery_pct=35.0,
                hardware_cost_per_lane_inr=1445.0,
            )
        )
        self.assertEqual(roi.total_hardware_capex_inr, 5780.0)
        self.assertGreater(roi.monthly_recovered_revenue_inr, 200000.0)
        self.assertLess(roi.payback_days, 2.0)
        self.assertGreater(roi.first_year_roi_pct, 1000.0)


if __name__ == "__main__":
    unittest.main()
