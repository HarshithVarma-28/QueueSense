"""Core QueueSense mathematical models: anti-glitch FSM, EWMA speed estimator, load balancer, and ROI."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

from .models import LaneState, LoadAlert, RoiAnalysis, RoiRequest, StatusBand

# Constants kept synchronized with firmware/QueueSense/QueueSense.ino
IR_COOLDOWN_MS = 1500
DESK_THRESHOLD_CM = 80.0
DESK_STEADY_SAMPLES = 3
MIN_VALID_BILL_SEC = 5.0
MAX_VALID_BILL_SEC = 900.0
EWMA_ALPHA = 0.30
MIN_AVG_BILL_MIN = 0.3
MAX_AVG_BILL_MIN = 15.0
FAST_WAIT_MAX_MIN = 5.0
MOD_WAIT_MAX_MIN = 10.0


def classify_wait_band(estimated_wait_min: float) -> StatusBand:
    """Map estimated wait time (minutes) to Traffic-Light status band."""
    if estimated_wait_min <= FAST_WAIT_MAX_MIN:
        return StatusBand.FAST
    if estimated_wait_min <= MOD_WAIT_MAX_MIN:
        return StatusBand.MODERATE
    return StatusBand.BUSY


def compute_wait_minutes(queue_count: int, avg_billing_min: float) -> float:
    """Core QueueSense formula: Wait = Current Queue Count * Average Billing Time."""
    safe_count = max(0, int(queue_count))
    safe_avg = max(MIN_AVG_BILL_MIN, min(MAX_AVG_BILL_MIN, float(avg_billing_min)))
    return round(safe_count * safe_avg, 2)


def update_ewma_billing_speed(current_avg_min: float, service_seconds: float) -> float:
    """Update rolling average billing speed via EWMA while rejecting sub-5s glitches."""
    if service_seconds < MIN_VALID_BILL_SEC or service_seconds > MAX_VALID_BILL_SEC:
        return round(current_avg_min, 2)
    measured_min = service_seconds / 60.0
    updated = (1.0 - EWMA_ALPHA) * current_avg_min + EWMA_ALPHA * measured_min
    clamped = max(MIN_AVG_BILL_MIN, min(MAX_AVG_BILL_MIN, updated))
    return round(clamped, 2)


@dataclass
class LaneSensorFSM:
    """Hardware-equivalent finite state machine for IR debounce and ultrasonic hysteresis."""

    queue_count: int = 0
    avg_billing_min: float = 2.0
    total_served: int = 0
    desk_busy: bool = False
    last_entry_ms: int = -IR_COOLDOWN_MS
    last_exit_ms: int = -IR_COOLDOWN_MS
    prev_entry_low: bool = False
    prev_exit_low: bool = False
    busy_consecutive: int = 0
    free_consecutive: int = 0
    desk_start_ms: int = 0
    _events: list[str] = field(default_factory=list)

    def step_ir_gates(self, now_ms: int, entry_low: bool, exit_low: bool) -> list[str]:
        """Process active-LOW IR sensor edges with 1.5s anti-glitch cooldown."""
        events: list[str] = []
        if entry_low and not self.prev_entry_low and (now_ms - self.last_entry_ms >= IR_COOLDOWN_MS):
            self.last_entry_ms = now_ms
            self.queue_count += 1
            events.append("entry")

        if exit_low and not self.prev_exit_low and (now_ms - self.last_exit_ms >= IR_COOLDOWN_MS):
            self.last_exit_ms = now_ms
            if self.queue_count > 0:
                self.queue_count -= 1
            self.total_served += 1
            events.append("exit")

        self.prev_entry_low = entry_low
        self.prev_exit_low = exit_low
        return events

    def step_ultrasonic(self, now_ms: int, distance_cm: float) -> bool:
        """Process ultrasonic readings with 3-sample hysteresis <= 80 cm."""
        present = 2.0 < distance_cm <= DESK_THRESHOLD_CM
        if present:
            self.busy_consecutive += 1
            self.free_consecutive = 0
            if not self.desk_busy and self.busy_consecutive >= DESK_STEADY_SAMPLES:
                self.desk_busy = True
                self.desk_start_ms = now_ms
                return True
        else:
            self.free_consecutive += 1
            self.busy_consecutive = 0
            if self.desk_busy and self.free_consecutive >= DESK_STEADY_SAMPLES:
                self.desk_busy = False
                elapsed_sec = max(0.0, (now_ms - self.desk_start_ms) / 1000.0)
                self.avg_billing_min = update_ewma_billing_speed(self.avg_billing_min, elapsed_sec)
                return True
        return False

    @property
    def estimated_wait_min(self) -> float:
        return compute_wait_minutes(self.queue_count, self.avg_billing_min)


def recommend_fastest_lane(lanes: Iterable[LaneState]) -> LaneState | None:
    """Select optimal lane minimizing wait time, breaking ties by service speed and desk state."""
    lane_list = list(lanes)
    if not lane_list:
        return None
    return min(
        lane_list,
        key=lambda lane: (
            lane.estimated_wait_min,
            lane.avg_billing_min,
            1 if lane.desk_busy else 0,
            lane.lane_id,
        ),
    )


def generate_operational_alerts(lanes: list[LaneState]) -> list[LoadAlert]:
    """Generate store-manager load-balancing & SLA alerts across all counters."""
    if not lanes:
        return []

    alerts: list[LoadAlert] = []
    waits = [lane.estimated_wait_min for lane in lanes]
    min_wait = min(waits)
    max_wait = max(waits)

    busiest = max(lanes, key=lambda lane: lane.estimated_wait_min)
    fastest = recommend_fastest_lane(lanes)

    if busiest.status_band == StatusBand.BUSY:
        alerts.append(
            LoadAlert(
                severity="high",
                title="Peak Wait Alert (>10 mins)",
                message=(
                    f"{busiest.lane_label} ({busiest.lane_id}) is at "
                    f"{busiest.estimated_wait_min:.1f} min. Redirect incoming shoppers to "
                    f"{fastest.lane_label} ({fastest.estimated_wait_min:.1f} min)."
                    if fastest and fastest.lane_id != busiest.lane_id
                    else f"{busiest.lane_label} is at {busiest.estimated_wait_min:.1f} min. Open an express counter."
                ),
                lane_id=busiest.lane_id,
            )
        )

    if len(lanes) >= 2 and (max_wait - min_wait) >= 6.0 and fastest:
        alerts.append(
            LoadAlert(
                severity="medium",
                title="Queue Imbalance Detected",
                message=(
                    f"{max_wait - min_wait:.1f} min spread between {busiest.lane_id} and "
                    f"{fastest.lane_id}. Signage & floor staff should route to {fastest.lane_id}."
                ),
                lane_id=fastest.lane_id,
            )
        )

    return alerts


def calculate_business_roi(req: RoiRequest) -> RoiAnalysis:
    """Compute hardware CapEx, prevented walkouts, recovered revenue, and payback days."""
    total_capex_inr = round(req.num_lanes * req.hardware_cost_per_lane_inr, 2)
    total_capex_usd = round(total_capex_inr / req.currency_rate_inr_per_usd, 2)

    daily_walkouts = req.daily_customers * (req.peak_walkout_rate_pct / 100.0)
    prevented_daily = daily_walkouts * (req.walkout_recovery_pct / 100.0)
    daily_rev_inr = prevented_daily * req.avg_basket_value_inr
    monthly_rev_inr = daily_rev_inr * 30.0
    annual_rev_inr = daily_rev_inr * 365.0

    payback_days = round(total_capex_inr / daily_rev_inr, 1) if daily_rev_inr > 0 else 9999.0
    first_year_roi = (
        round(((annual_rev_inr - total_capex_inr) / total_capex_inr) * 100.0, 1)
        if total_capex_inr > 0
        else 0.0
    )

    return RoiAnalysis(
        total_hardware_capex_inr=total_capex_inr,
        total_hardware_capex_usd=total_capex_usd,
        prevented_walkouts_per_day=round(prevented_daily, 2),
        daily_recovered_revenue_inr=round(daily_rev_inr, 2),
        monthly_recovered_revenue_inr=round(monthly_rev_inr, 2),
        monthly_recovered_revenue_usd=round(monthly_rev_inr / req.currency_rate_inr_per_usd, 2),
        annual_recovered_revenue_inr=round(annual_rev_inr, 2),
        payback_days=payback_days,
        first_year_roi_pct=first_year_roi,
    )
