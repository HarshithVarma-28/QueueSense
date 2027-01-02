"""Pydantic models for QueueSense edge telemetry, multi-lane state, and business ROI."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class StatusBand(StrEnum):
    FAST = "FAST"
    MODERATE = "MODERATE"
    BUSY = "BUSY"


class LaneTelemetryIn(BaseModel):
    """Telemetry payload pushed by an ESP32 QueueSense lane node."""

    lane_id: str = Field(..., min_length=1, max_length=32, examples=["LANE-01"])
    lane_label: str = Field(default="Counter", max_length=64)
    queue_count: int = Field(..., ge=0, le=500)
    avg_billing_min: float = Field(..., gt=0.0, le=60.0)
    estimated_wait_min: float | None = Field(default=None, ge=0.0)
    desk_busy: bool = False
    desk_distance_cm: float = Field(default=999.0, ge=0.0)
    total_served: int = Field(default=0, ge=0)
    uptime_sec: int = Field(default=0, ge=0)
    last_event: str = Field(default="Telemetry sync", max_length=128)


class LaneState(BaseModel):
    """Canonical live state of a single checkout / service lane."""

    lane_id: str
    lane_label: str
    lane_type: str = "Standard Counter"
    queue_count: int = 0
    avg_billing_min: float = 2.0
    estimated_wait_min: float = 0.0
    status_band: StatusBand = StatusBand.FAST
    desk_busy: bool = False
    desk_distance_cm: float = 999.0
    total_served: int = 0
    sla_breaches: int = 0
    source: str = "simulator"
    last_event: str = "Initialized"
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class DeskUpdateIn(BaseModel):
    """Simulated or sensor-driven ultrasonic billing desk state transition."""

    busy: bool
    distance_cm: float = Field(default=45.0, ge=2.0, le=400.0)
    service_seconds: float | None = Field(default=None, ge=0.0, le=1800.0)


class LoadAlert(BaseModel):
    """Actionable operational recommendation for store managers."""

    severity: str
    title: str
    message: str
    lane_id: str | None = None


class StoreSnapshot(BaseModel):
    """Complete multi-lane snapshot sent over REST and WebSocket."""

    lanes: list[LaneState]
    fastest_lane_id: str | None = None
    fastest_lane_label: str | None = None
    fastest_wait_min: float = 0.0
    total_waiting: int = 0
    total_served: int = 0
    store_avg_wait_min: float = 0.0
    sla_compliance_pct: float = 100.0
    simulator_running: bool = False
    usb_connected: bool = False
    usb_verified: bool = False
    usb_port: str | None = None
    active_mode: str = "standby"
    alerts: list[LoadAlert] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class RoiRequest(BaseModel):
    """Commercial business parameters for QueueSense payback & ROI estimation."""

    num_lanes: int = Field(default=4, ge=1, le=200)
    daily_customers: int = Field(default=600, ge=10, le=100000)
    avg_basket_value_inr: float = Field(default=450.0, gt=0.0)
    peak_walkout_rate_pct: float = Field(default=8.0, ge=0.0, le=50.0)
    walkout_recovery_pct: float = Field(default=35.0, ge=1.0, le=90.0)
    hardware_cost_per_lane_inr: float = Field(default=1445.0, gt=0.0)
    currency_rate_inr_per_usd: float = Field(default=84.0, gt=0.0)


class RoiAnalysis(BaseModel):
    """Computed unit economics, recovered revenue, and payback timeline."""

    total_hardware_capex_inr: float
    total_hardware_capex_usd: float
    prevented_walkouts_per_day: float
    daily_recovered_revenue_inr: float
    monthly_recovered_revenue_inr: float
    monthly_recovered_revenue_usd: float
    annual_recovered_revenue_inr: float
    payback_days: float
    first_year_roi_pct: float
