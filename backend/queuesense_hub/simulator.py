"""Multi-lane store state manager and realistic Poisson checkout physics simulator."""

from __future__ import annotations

import random
from datetime import UTC, datetime

from .engine import (
    classify_wait_band,
    compute_wait_minutes,
    generate_operational_alerts,
    recommend_fastest_lane,
    update_ewma_billing_speed,
)
from .models import DeskUpdateIn, LaneState, LaneTelemetryIn, StoreSnapshot


class MultiLaneManager:
    """Maintains live state across N checkout lanes and supports hardware + simulated updates."""

    def __init__(self, rng_seed: int | None = None) -> None:
        self._rng = random.Random(rng_seed)
        self.simulator_running: bool = True
        self._total_samples: int = 0
        self._sla_ok_samples: int = 0
        self.lanes: dict[str, LaneState] = self._default_lanes()
        # Track remaining service seconds per simulated lane
        self._sim_service_remaining: dict[str, float] = {lid: 0.0 for lid in self.lanes}
        self._sim_service_duration: dict[str, float] = {lid: 0.0 for lid in self.lanes}

    @staticmethod
    def _default_lanes() -> dict[str, LaneState]:
        presets = [
            ("LANE-01", "Counter 01 • Express", "Express (≤10 Items)", 2, 1.1, 18),
            ("LANE-02", "Counter 02 • Standard", "Full Basket / Trolley", 4, 2.0, 13),
            ("LANE-03", "Counter 03 • Canteen", "Quick Meals & Beverages", 1, 0.9, 27),
            ("LANE-04", "Counter 04 • Bulk Cart", "Family / Monthly Carts", 5, 2.4, 9),
        ]
        result: dict[str, LaneState] = {}
        for lid, label, ltype, count, avg, served in presets:
            wait = compute_wait_minutes(count, avg)
            result[lid] = LaneState(
                lane_id=lid,
                lane_label=label,
                lane_type=ltype,
                queue_count=count,
                avg_billing_min=avg,
                estimated_wait_min=wait,
                status_band=classify_wait_band(wait),
                desk_busy=count > 0,
                desk_distance_cm=42.0 if count > 0 else 185.0,
                total_served=served,
                source="simulator",
                last_event="Baseline ready",
            )
        return result

    def _refresh_derived(self, lane: LaneState) -> None:
        lane.estimated_wait_min = compute_wait_minutes(lane.queue_count, lane.avg_billing_min)
        lane.status_band = classify_wait_band(lane.estimated_wait_min)
        lane.updated_at = datetime.now(UTC)
        self._total_samples += 1
        if lane.estimated_wait_min <= 10.0:
            self._sla_ok_samples += 1
        else:
            lane.sla_breaches += 1

    def ingest_hardware_telemetry(self, pkt: LaneTelemetryIn) -> LaneState:
        """Upsert live state from an ESP32 QueueSense node."""
        existing = self.lanes.get(pkt.lane_id)
        wait = compute_wait_minutes(pkt.queue_count, pkt.avg_billing_min)
        lane = LaneState(
            lane_id=pkt.lane_id,
            lane_label=pkt.lane_label or (existing.lane_label if existing else pkt.lane_id),
            lane_type=existing.lane_type if existing else "ESP32 Hardware Node",
            queue_count=pkt.queue_count,
            avg_billing_min=round(pkt.avg_billing_min, 2),
            estimated_wait_min=wait,
            status_band=classify_wait_band(wait),
            desk_busy=pkt.desk_busy,
            desk_distance_cm=pkt.desk_distance_cm,
            total_served=pkt.total_served,
            sla_breaches=existing.sla_breaches if existing else 0,
            source="esp32-hardware",
            last_event=pkt.last_event,
        )
        self.lanes[pkt.lane_id] = lane
        self._refresh_derived(lane)
        return lane

    def record_entry(self, lane_id: str, source: str = "API") -> LaneState:
        lane = self._get_or_create_lane(lane_id)
        lane.queue_count += 1
        lane.last_event = f"+1 Shopper Entry ({source})"
        self._refresh_derived(lane)
        return lane

    def record_exit(self, lane_id: str, source: str = "API") -> LaneState:
        lane = self._get_or_create_lane(lane_id)
        if lane.queue_count > 0:
            lane.queue_count -= 1
        lane.total_served += 1
        lane.last_event = f"-1 Shopper Exit ({source})"
        self._refresh_derived(lane)
        return lane

    def update_desk(self, lane_id: str, payload: DeskUpdateIn) -> LaneState:
        lane = self._get_or_create_lane(lane_id)
        lane.desk_busy = payload.busy
        lane.desk_distance_cm = payload.distance_cm
        if not payload.busy and payload.service_seconds is not None:
            lane.avg_billing_min = update_ewma_billing_speed(
                lane.avg_billing_min, payload.service_seconds
            )
            lane.last_event = f"Desk FREE ({payload.service_seconds:.0f}s service)"
        elif payload.busy:
            lane.last_event = f"Desk BUSY ({payload.distance_cm:.0f} cm)"
        else:
            lane.last_event = "Desk FREE"
        self._refresh_derived(lane)
        return lane

    def reset_lane(self, lane_id: str) -> LaneState:
        lane = self._get_or_create_lane(lane_id)
        lane.queue_count = 0
        lane.avg_billing_min = 2.0
        lane.desk_busy = False
        lane.desk_distance_cm = 200.0
        lane.total_served = 0
        lane.sla_breaches = 0
        lane.last_event = "Manual Reset"
        self._sim_service_remaining[lane_id] = 0.0
        self._refresh_derived(lane)
        return lane

    def step_simulation(self, dt_sec: float = 1.0) -> None:
        """Advance multi-lane store physics by dt_sec using shopper routing + service variance."""
        if not self.simulator_running:
            return

        # 1. Process ongoing checkouts at each desk
        for lid, lane in self.lanes.items():
            if lane.source == "esp32-hardware":
                continue

            if lane.queue_count > 0 and self._sim_service_remaining.get(lid, 0.0) <= 0.0:
                # Start serving next shopper at desk with realistic +/-30% variance
                base_sec = lane.avg_billing_min * 60.0
                actual_sec = max(12.0, base_sec * self._rng.uniform(0.7, 1.35))
                # Speed up simulation clock 8x so live web demo visibly evolves every few seconds
                self._sim_service_duration[lid] = actual_sec
                self._sim_service_remaining[lid] = actual_sec / 8.0
                lane.desk_busy = True
                lane.desk_distance_cm = round(self._rng.uniform(28.0, 62.0), 1)
                lane.last_event = "Desk BUSY (timing checkout)"
                self._refresh_derived(lane)

            elif self._sim_service_remaining.get(lid, 0.0) > 0.0:
                self._sim_service_remaining[lid] -= dt_sec
                if self._sim_service_remaining[lid] <= 0.0:
                    # Finish checkout: update EWMA billing speed and decrement queue
                    service_sec = self._sim_service_duration[lid]
                    lane.avg_billing_min = update_ewma_billing_speed(
                        lane.avg_billing_min, service_sec
                    )
                    if lane.queue_count > 0:
                        lane.queue_count -= 1
                    lane.total_served += 1
                    lane.desk_busy = lane.queue_count > 0
                    lane.desk_distance_cm = 45.0 if lane.desk_busy else 185.0
                    lane.last_event = f"Completed checkout ({service_sec:.0f}s)"
                    self._refresh_derived(lane)

        # 2. Stochastic shopper arrival (mostly chooses shortest lane thanks to QueueSense!)
        sim_lanes = [lane for lane in self.lanes.values() if lane.source != "esp32-hardware"]
        if sim_lanes and self._rng.random() < 0.28:
            fastest = recommend_fastest_lane(sim_lanes)
            if fastest and self._rng.random() < 0.72:
                chosen = fastest
            else:
                chosen = self._rng.choice(sim_lanes)
            if chosen.queue_count < 12:
                chosen.queue_count += 1
                chosen.last_event = "+1 Entry (IR Gate)"
                self._refresh_derived(chosen)

    def _get_or_create_lane(self, lane_id: str) -> LaneState:
        if lane_id not in self.lanes:
            self.lanes[lane_id] = LaneState(
                lane_id=lane_id,
                lane_label=lane_id,
                source="api",
            )
        return self.lanes[lane_id]

    def build_snapshot(self) -> StoreSnapshot:
        lane_list = sorted(self.lanes.values(), key=lambda lane: lane.lane_id)
        fastest = recommend_fastest_lane(lane_list)
        total_waiting = sum(lane.queue_count for lane in lane_list)
        total_served = sum(lane.total_served for lane in lane_list)
        avg_wait = (
            round(sum(lane.estimated_wait_min for lane in lane_list) / len(lane_list), 2)
            if lane_list
            else 0.0
        )
        sla_pct = (
            round((self._sla_ok_samples / self._total_samples) * 100.0, 1)
            if self._total_samples > 0
            else 100.0
        )
        return StoreSnapshot(
            lanes=lane_list,
            fastest_lane_id=fastest.lane_id if fastest else None,
            fastest_lane_label=fastest.lane_label if fastest else None,
            fastest_wait_min=fastest.estimated_wait_min if fastest else 0.0,
            total_waiting=total_waiting,
            total_served=total_served,
            store_avg_wait_min=avg_wait,
            sla_compliance_pct=sla_pct,
            simulator_running=self.simulator_running,
            alerts=generate_operational_alerts(lane_list),
        )
